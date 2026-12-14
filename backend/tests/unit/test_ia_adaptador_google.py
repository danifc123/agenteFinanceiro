"""Adaptador Google (Gemini generateContent) com transporte simulado."""

import json

import httpx
import pytest

from app.exceptions import (
    ChaveRecusada,
    ErroNegocio,
    LimiteDoProvedor,
    ProvedorIndisponivel,
)
from app.ia.adaptadores.google import ProvedorGoogle
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.provedor import MensagemIA

_CHAVE = "AIzaSyChaveSecretaDoGoogle-0000"


async def _resolver(host: str, porta: int) -> list[str]:
    return ["142.250.78.10"]


def _provedor(handler, modelo: str = "modelo-de-teste") -> ProvedorGoogle:
    cliente = ClienteSeguro(resolver=_resolver, transport=httpx.MockTransport(handler))
    return ProvedorGoogle(cliente=cliente, chave=_CHAVE, modelo=modelo)


def _resposta_ok(*textos: str) -> httpx.Response:
    partes = [{"text": texto} for texto in textos]
    return httpx.Response(
        200, json={"candidates": [{"content": {"role": "model", "parts": partes}}]}
    )


_MENSAGENS = [
    MensagemIA(papel="user", conteudo="Quanto gastei?"),
    MensagemIA(papel="assistant", conteudo="R$ 10."),
    MensagemIA(papel="user", conteudo="E em março?"),
]


async def test_chave_vai_no_cabecalho_e_nunca_na_url() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return _resposta_ok("ok")

    await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)

    requisicao = recebidas[0]
    assert requisicao.headers["x-goog-api-key"] == _CHAVE
    assert _CHAVE not in str(requisicao.url)
    assert requisicao.url.query == b""


async def test_requisicao_tem_endereco_e_corpo_no_formato_da_api() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return _resposta_ok("ok")

    await _provedor(handler).completar(sistema="Você é um assistente.", mensagens=_MENSAGENS)

    requisicao = recebidas[0]
    assert requisicao.method == "POST"
    assert requisicao.headers["Host"] == "generativelanguage.googleapis.com"
    assert requisicao.url.path == "/v1beta/models/modelo-de-teste:generateContent"
    assert requisicao.headers["Content-Type"] == "application/json"
    corpo = json.loads(requisicao.content)
    assert corpo["systemInstruction"] == {"parts": [{"text": "Você é um assistente."}]}
    assert corpo["contents"] == [
        {"role": "user", "parts": [{"text": "Quanto gastei?"}]},
        {"role": "model", "parts": [{"text": "R$ 10."}]},
        {"role": "user", "parts": [{"text": "E em março?"}]},
    ]
    assert corpo["generationConfig"]["maxOutputTokens"] > 0


async def test_prefixo_models_barra_no_nome_do_modelo_e_aceito() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return _resposta_ok("ok")

    await _provedor(handler, modelo="models/gemini-x").completar(sistema="s", mensagens=_MENSAGENS)

    assert recebidas[0].url.path == "/v1beta/models/gemini-x:generateContent"


@pytest.mark.parametrize(
    "modelo",
    ["a/b", "a?key=outra", "..", "a:b", "a b", "a#b", "modelo%2Fx", "a\nb", "../../v1/models"],
)
async def test_nome_de_modelo_que_poderia_alterar_o_caminho_e_recusado_sem_chamar_a_rede(
    modelo: str,
) -> None:
    chamadas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        return _resposta_ok("ok")

    with pytest.raises(ErroNegocio) as erro:
        await _provedor(handler, modelo=modelo).completar(sistema="s", mensagens=_MENSAGENS)

    assert "modelo" in erro.value.mensagem
    assert chamadas == []


async def test_resposta_junta_as_partes_de_texto() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _resposta_ok("Primeira. ", "Segunda.")

    assert (
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)
        == "Primeira. Segunda."
    )


@pytest.mark.parametrize(
    "corpo",
    [
        {"candidates": []},
        {"promptFeedback": {"blockReason": "SAFETY"}},
        {"candidates": [{"finishReason": "SAFETY"}]},
        {"candidates": [{"content": {"parts": [{"inlineData": {}}]}}]},
        {"candidates": [{"content": {"parts": []}}]},
        {"candidates": "x"},
        ["lista"],
    ],
)
async def test_resposta_sem_texto_ou_bloqueada_vira_provedor_indisponivel(corpo: object) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=corpo)

    with pytest.raises(ProvedorIndisponivel):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


async def test_resposta_que_nao_e_json_vira_provedor_indisponivel() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"<html>erro</html>")

    with pytest.raises(ProvedorIndisponivel):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


async def test_chave_invalida_vem_como_400_com_motivo_api_key_invalid_e_vira_chave_recusada() -> (
    None
):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            400,
            json={
                "error": {
                    "code": 400,
                    "status": "INVALID_ARGUMENT",
                    "details": [{"reason": "API_KEY_INVALID"}],
                }
            },
        )

    with pytest.raises(ChaveRecusada):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [400, 404, 422])
async def test_outros_pedidos_recusados_orientam_a_conferir_o_modelo_sem_ecoar_o_corpo(
    status: int,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status, json={"error": {"message": f"eco {_CHAVE}", "details": [{"reason": "OUTRO"}]}}
        )

    with pytest.raises(ErroNegocio) as erro:
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)

    assert "modelo" in erro.value.mensagem
    assert _CHAVE not in erro.value.mensagem


async def test_400_com_corpo_que_nao_e_json_nao_quebra_e_vira_pedido_recusado() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, content=b"texto solto")

    with pytest.raises(ErroNegocio):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [401, 403])
async def test_chave_recusada_nos_status_de_autenticacao(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status)

    with pytest.raises(ChaveRecusada):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [402, 429])
async def test_limite_ou_credito_esgotado_vira_limite_do_provedor(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status)

    with pytest.raises(LimiteDoProvedor):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [500, 503, 504])
async def test_erro_de_servidor_do_provedor_vira_indisponivel(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status)

    with pytest.raises(ProvedorIndisponivel):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


async def test_falha_de_conexao_vira_indisponivel_sem_a_chave() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"falhou com {request.headers['x-goog-api-key']}")

    with pytest.raises(ProvedorIndisponivel) as erro:
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)

    assert _CHAVE not in erro.value.mensagem


@pytest.mark.parametrize(
    ("status", "esperado"),
    [(401, ChaveRecusada), (429, LimiteDoProvedor), (503, ProvedorIndisponivel)],
)
async def test_nenhuma_mensagem_de_erro_contem_a_chave(status: int, esperado: type) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, text=f"corpo com {_CHAVE}")

    with pytest.raises(esperado) as erro:
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)

    assert _CHAVE not in str(erro.value)
    assert _CHAVE not in erro.value.mensagem


async def test_testar_faz_uma_chamada_minima_e_aceita_resposta_sem_texto() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return httpx.Response(200, json={"candidates": [{"finishReason": "MAX_TOKENS"}]})

    await _provedor(handler).testar()

    assert len(recebidas) == 1
    assert json.loads(recebidas[0].content)["generationConfig"]["maxOutputTokens"] <= 32


async def test_testar_com_chave_invalida_levanta_chave_recusada() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": {"details": [{"reason": "API_KEY_INVALID"}]}})

    with pytest.raises(ChaveRecusada):
        await _provedor(handler).testar()


def test_fabrica_devolve_o_adaptador_google_para_a_configuracao_google() -> None:
    from app.ia.fabrica import criar_provedor
    from app.models import ConfiguracaoIA
    from app.models.enums import TipoProvedorIA

    configuracao = ConfiguracaoIA(provedor=TipoProvedorIA.Google, modelo="m")

    assert isinstance(criar_provedor(configuracao, _CHAVE), ProvedorGoogle)
