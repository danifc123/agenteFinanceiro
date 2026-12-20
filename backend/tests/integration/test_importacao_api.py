"""Importação de extrato e fatura em PDF, com o ProvedorIAFake e PDFs sintéticos."""

import json
from datetime import date

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI

from app.config import Settings, get_settings
from app.dependencies import get_fabrica_provedor, get_hoje, get_limitador_importacao
from app.exceptions import ProvedorIndisponivel
from app.ia.limite import LimitadorDeUso
from app.ia.provedor import TextoCortado
from tests.fakes.pdf import criar_pdf, proteger
from tests.fakes.provedor_ia import ProvedorIAFake

_PREVIA = "/api/importacao/extrato"
_CONFIRMAR = "/api/importacao/confirmar"
_PDF = criar_pdf(
    [
        "Extrato de Ana  CPF 123.456.789-09",
        "Agencia: 0001  Conta: 98765-4",
        "12/11 Mercado Central -45,90",
        "05/11 Salario 3.000,00",
        "10/11 Pagamento de fatura -1.250,00",
    ]
)
_MERCADO = ["2026-11-12", "Mercado Central", 45.90, "D", "V", "Alimentação", ""]
_SALARIO = ["2026-11-05", "Salário", 3000.00, "R", "F", "", ""]
_FATURA = ["2026-11-10", "Pagamento de fatura", 1250.00, "D", "V", "", "P"]


@pytest.fixture
def fake(api: FastAPI, settings: Settings) -> ProvedorIAFake:
    com_ia = settings.model_copy(update={"ia_chaves_criptografia": Fernet.generate_key().decode()})
    api.dependency_overrides[get_settings] = lambda: com_ia
    fake = ProvedorIAFake(resposta=json.dumps([_MERCADO, _SALARIO, _FATURA]))
    api.dependency_overrides[get_fabrica_provedor] = lambda: lambda _configuracao, _chave: fake
    api.dependency_overrides[get_hoje] = lambda: date(2026, 12, 15)
    limitador = LimitadorDeUso(maximo=10, janela_segundos=86400)
    api.dependency_overrides[get_limitador_importacao] = lambda: limitador
    return fake


@pytest.fixture
async def pronta(client: httpx.AsyncClient, ana: dict, fake: ProvedorIAFake) -> dict:
    resposta = await client.post(
        "/api/ia/provedor",
        json={"provedor": 0, "modelo": "m", "chaveApi": "sk-teste-1234", "consentimento": True},
        headers=ana["headers"],
    )
    assert resposta.status_code == 201
    return ana["headers"]


async def _enviar(client, headers, pdf=_PDF, origem="conta", consentimento="true"):
    return await client.post(
        _PREVIA,
        params={"origem": origem, "consentimento": consentimento},
        content=pdf,
        headers={**headers, "Content-Type": "application/pdf"},
    )


def _item(**mudancas) -> dict:
    base = {
        "natureza": "despesa",
        "data": "2026-11-12",
        "descricao": "Mercado Central",
        "valor": 45.90,
        "tipo": 1,
        "categoriaId": None,
    }
    return base | mudancas


async def _confirmar(client, headers, *itens):
    return await client.post(_CONFIRMAR, json={"itens": list(itens)}, headers=headers)


# region prévia


async def test_previa_traz_os_campos_do_formulario_e_nao_grava_nada(client, pronta):
    resposta = await _enviar(client, pronta)

    assert resposta.status_code == 200, resposta.text
    mercado, salario, fatura = resposta.json()["itens"]
    assert mercado["natureza"] == "despesa"
    assert mercado["data"] == "2026-11-12"
    assert mercado["descricao"] == "Mercado Central"
    assert mercado["valor"] == 45.90
    assert mercado["tipo"] == 1
    assert mercado["categoriaId"] is not None
    assert mercado["marcado"] is True
    assert salario["natureza"] == "receita"
    assert salario["tipo"] == 0
    assert fatura["selo"] == "pagamento_fatura"
    assert fatura["marcado"] is False
    assert (await client.get("/api/despesas", headers=pronta)).json() == []
    assert (await client.get("/api/receitas", headers=pronta)).json() == []


async def test_provedor_nao_recebe_cpf_agencia_nem_conta(client, pronta, fake):
    await _enviar(client, pronta)

    [chamada] = fake.chamadas
    enviado = chamada.mensagens[0].conteudo
    assert "Mercado Central" in enviado
    for segredo in ("123.456.789-09", "0001", "98765-4"):
        assert segredo not in enviado


async def test_categoria_que_nao_existe_vira_nula(client, pronta, fake):
    fake.resposta = json.dumps([[*_MERCADO[:5], "Inventada", ""]])

    resposta = await _enviar(client, pronta)

    assert resposta.json()["itens"][0]["categoriaId"] is None


async def test_valor_que_nao_esta_no_pdf_nao_entra_na_previa(client, pronta, fake):
    inventado = ["2026-11-13", "Inventado", 999.99, "D", "V", "", ""]
    fake.resposta = json.dumps([_MERCADO, inventado])

    resposta = await _enviar(client, pronta)

    assert [i["descricao"] for i in resposta.json()["itens"]] == ["Mercado Central"]


async def test_sem_nenhuma_movimentacao_responde_400(client, pronta, fake):
    fake.resposta = "[]"

    resposta = await _enviar(client, pronta)

    assert resposta.status_code == 400
    assert "Não encontrei movimentações" in resposta.json()["message"]


async def test_resposta_cortada_pede_para_dividir(client, pronta, fake):
    fake.resposta = TextoCortado(json.dumps([_MERCADO])[:-1])

    resposta = await _enviar(client, pronta)

    assert resposta.status_code == 400
    assert "período menor" in resposta.json()["message"]
    assert "extrato" in resposta.json()["message"]


async def test_fatura_grande_demais_nao_manda_dividir_o_periodo(client, pronta, fake):
    fake.resposta = TextoCortado("[")

    resposta = await _enviar(client, pronta, origem="cartao")

    assert resposta.status_code == 400
    assert "fatura tem lançamentos demais" in resposta.json()["message"]


async def test_leitura_pede_resposta_longa_ao_provedor(client, pronta, fake):
    await _enviar(client, pronta)

    assert fake.respostas_longas == [True]


async def test_resposta_fora_do_formato_responde_502(client, pronta, fake):
    fake.resposta = "Claro! Aqui estão seus gastos."

    assert (await _enviar(client, pronta)).status_code == 502


async def test_falha_do_provedor_responde_502(client, pronta, fake):
    fake.falha = ProvedorIndisponivel()

    assert (await _enviar(client, pronta)).status_code == 502


async def test_ja_lancado_vem_como_possivel_repetido_e_desmarcado(client, pronta):
    assert (await _confirmar(client, pronta, _item())).status_code == 201

    mercado, salario, _ = (await _enviar(client, pronta)).json()["itens"]

    assert mercado["possivelRepetido"] is True
    assert mercado["marcado"] is False
    assert salario["possivelRepetido"] is False


async def test_um_lancamento_existente_marca_so_uma_de_duas_compras_iguais(client, pronta, fake):
    fake.resposta = json.dumps([_MERCADO, _MERCADO])
    await _confirmar(client, pronta, _item())

    itens = (await _enviar(client, pronta)).json()["itens"]

    assert [i["possivelRepetido"] for i in itens] == [True, False]


# endregion


# region recusas


@pytest.mark.parametrize("consentimento", ["false", ""])
async def test_sem_consentimento_nao_chama_a_ia(client, pronta, fake, consentimento):
    resposta = await _enviar(client, pronta, consentimento=consentimento)

    assert resposta.status_code in (400, 422)
    assert fake.chamadas == []


@pytest.mark.parametrize(
    "pdf",
    [b"nao sou pdf", criar_pdf([]), proteger(_PDF, "1234"), b"%PDF-" + b"0" * (5 * 1024 * 1024)],
    ids=["outro-arquivo", "escaneado", "com-senha", "grande"],
)
async def test_arquivo_recusado_nao_chama_a_ia(client, pronta, fake, pdf):
    resposta = await _enviar(client, pronta, pdf=pdf)

    assert resposta.status_code == 400
    assert fake.chamadas == []


async def test_envio_em_blocos_sem_content_length_para_no_limite(client, pronta, fake):
    async def blocos():
        yield b"%PDF-"
        for _ in range(7):
            yield b"0" * (1024 * 1024)

    resposta = await _enviar(client, pronta, pdf=blocos())

    assert resposta.status_code == 400
    assert "5 MB" in resposta.json()["message"]


async def test_sem_provedor_cadastrado_responde_400(client, ana, fake):
    resposta = await _enviar(client, ana["headers"])

    assert resposta.status_code == 400
    assert "provedor de IA" in resposta.json()["message"]


async def test_sem_login_responde_401(client, fake):
    assert (await _enviar(client, {})).status_code == 401
    assert (await _confirmar(client, {}, _item())).status_code == 401


async def test_decima_primeira_leitura_do_dia_responde_429(client, pronta, fake):
    for _ in range(10):
        assert (await _enviar(client, pronta)).status_code == 200

    resposta = await _enviar(client, pronta)

    assert resposta.status_code == 429
    assert len(fake.chamadas) == 10


# endregion


# region confirmação


async def test_confirmar_cria_receitas_e_despesas_normais(client, pronta):
    resposta = await _confirmar(
        client,
        pronta,
        _item(),
        _item(natureza="receita", descricao="Salário", valor=3000, tipo=0),
    )

    assert resposta.status_code == 201, resposta.text
    assert resposta.json() == {"despesas": 1, "receitas": 1}
    [despesa] = (await client.get("/api/despesas", headers=pronta)).json()
    [receita] = (await client.get("/api/receitas", headers=pronta)).json()
    assert despesa["descricao"] == "Mercado Central"
    assert despesa["valor"] == 45.90
    assert despesa["tipo"] == 1
    assert despesa["data"].startswith("2026-11-12T00:00:00")
    assert receita["valor"] == 3000


@pytest.mark.parametrize(
    "invalido",
    [
        {"valor": 0},
        {"valor": -5},
        {"descricao": "   "},
        {"descricao": "a" * 501},
        {"natureza": "outra"},
        {"data": "ontem"},
        {"categoriaId": "00000000-0000-0000-0000-000000000001"},
    ],
)
async def test_um_item_invalido_impede_todos(client, pronta, invalido):
    resposta = await _confirmar(client, pronta, _item(), _item(**invalido))

    assert resposta.status_code in (400, 422)
    assert (await client.get("/api/despesas", headers=pronta)).json() == []


async def test_categoria_de_outro_usuario_impede_a_importacao(client, pronta, bruno):
    criada = await client.post(
        "/api/categorias", json={"nome": "Do Bruno", "tipo": 1}, headers=bruno["headers"]
    )
    assert criada.status_code == 201, criada.text

    resposta = await _confirmar(client, pronta, _item(categoriaId=criada.json()["id"]))

    assert resposta.status_code == 400
    assert (await client.get("/api/despesas", headers=pronta)).json() == []


async def test_categoria_de_receita_em_uma_despesa_e_recusada(client, pronta):
    criada = await client.post("/api/categorias", json={"nome": "Bicos", "tipo": 0}, headers=pronta)

    resposta = await _confirmar(client, pronta, _item(categoriaId=criada.json()["id"]))

    assert resposta.status_code == 400


async def test_lista_vazia_ou_grande_demais_e_recusada(client, pronta):
    assert (await _confirmar(client, pronta)).status_code == 422
    assert (await _confirmar(client, pronta, *[_item()] * 301)).status_code == 422


# endregion
