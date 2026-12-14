"""POST /api/ia/provedor/teste com o ProvedorIAFake (spec ai-provider: Usuário testa a chave)."""

import asyncio
import logging
from collections.abc import Sequence

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI

from app.config import Settings, get_settings
from app.dependencies import get_fabrica_provedor, get_limitador_teste
from app.exceptions import ChaveRecusada, ErroDominio, LimiteDoProvedor, ProvedorIndisponivel
from app.ia.limite import LimitadorDeUso
from app.ia.provedor import MensagemIA
from app.models import ConfiguracaoIA
from tests.fakes.provedor_ia import ProvedorIAFake

_ROTA = "/api/ia/provedor"
_TESTE = "/api/ia/provedor/teste"
_CHAVE = "sk-chave-do-teste-ABCD1234"


class RelogioFalso:
    def __init__(self) -> None:
        self.agora = 1000.0

    def __call__(self) -> float:
        return self.agora


class FabricaDeTeste:
    """Fabrica que devolve o fake e registra com qual chave e configuração foi chamada."""

    def __init__(self, fake: ProvedorIAFake) -> None:
        self.fake = fake
        self.chaves_recebidas: list[str] = []
        self.configuracoes: list[ConfiguracaoIA] = []

    def __call__(self, configuracao: ConfiguracaoIA, chave: str) -> ProvedorIAFake:
        self.chaves_recebidas.append(chave)
        self.configuracoes.append(configuracao)
        return self.fake


class ProvedorTravado:
    """Provedor que nunca responde, para provar o prazo máximo do teste."""

    async def completar(self, *, sistema: str, mensagens: Sequence[MensagemIA]) -> str:
        await asyncio.sleep(60)
        return ""

    async def testar(self) -> None:
        await asyncio.sleep(60)


class ProvedorQueQuebra:
    """Provedor que levanta erro inesperado cujo texto contém a chave."""

    async def completar(self, *, sistema: str, mensagens: Sequence[MensagemIA]) -> str:
        return ""

    async def testar(self) -> None:
        raise RuntimeError(f"falha com a chave {_CHAVE} no cabeçalho")


@pytest.fixture
def fabrica(api: FastAPI, settings: Settings) -> FabricaDeTeste:
    com_ia = settings.model_copy(update={"ia_chaves_criptografia": Fernet.generate_key().decode()})
    api.dependency_overrides[get_settings] = lambda: com_ia
    fabrica = FabricaDeTeste(ProvedorIAFake())
    api.dependency_overrides[get_fabrica_provedor] = lambda: fabrica
    return fabrica


@pytest.fixture
def relogio(api: FastAPI) -> RelogioFalso:
    relogio = RelogioFalso()
    limitador = LimitadorDeUso(maximo=5, janela_segundos=60, relogio=relogio)
    api.dependency_overrides[get_limitador_teste] = lambda: limitador
    return relogio


async def _cadastrar(client: httpx.AsyncClient, headers: dict[str, str]) -> None:
    resposta = await client.post(
        _ROTA,
        json={"provedor": 0, "modelo": "m", "chaveApi": _CHAVE, "consentimento": True},
        headers=headers,
    )
    assert resposta.status_code == 201


@pytest.fixture
async def ana_configurada(client: httpx.AsyncClient, ana: dict, fabrica: FabricaDeTeste) -> dict:
    await _cadastrar(client, ana["headers"])
    return ana


async def test_chave_aceita_informa_sucesso_e_usa_a_chave_decifrada_do_proprio_usuario(
    client: httpx.AsyncClient, ana_configurada: dict, fabrica: FabricaDeTeste, relogio: RelogioFalso
) -> None:
    resposta = await client.post(_TESTE, headers=ana_configurada["headers"])

    assert resposta.status_code == 200
    assert resposta.json()["sucesso"] is True
    assert fabrica.chaves_recebidas == [_CHAVE]
    assert fabrica.fake.testes == 1
    assert _CHAVE not in resposta.text


@pytest.mark.parametrize(
    ("falha", "status", "trecho"),
    [
        (ChaveRecusada(), 400, "recusou a chave"),
        (ProvedorIndisponivel(), 502, "indisponível"),
        (LimiteDoProvedor(), 502, "limite de uso"),
    ],
)
async def test_falhas_do_provedor_viram_resposta_clara_sem_expor_a_chave(
    client: httpx.AsyncClient,
    ana_configurada: dict,
    fabrica: FabricaDeTeste,
    relogio: RelogioFalso,
    falha: ErroDominio,
    status: int,
    trecho: str,
) -> None:
    fabrica.fake.falha = falha

    resposta = await client.post(_TESTE, headers=ana_configurada["headers"])

    assert resposta.status_code == status
    assert trecho in resposta.json()["message"]
    assert _CHAVE not in resposta.text


async def test_provedor_que_nao_responde_falha_por_indisponibilidade_dentro_do_prazo(
    api: FastAPI,
    client: httpx.AsyncClient,
    ana_configurada: dict,
    fabrica: FabricaDeTeste,
    relogio: RelogioFalso,
) -> None:
    from app.services import ia as servico_ia

    servico_ia.PRAZO_TESTE_SEGUNDOS  # noqa: B018 - a constante precisa existir e valer 10
    assert servico_ia.PRAZO_TESTE_SEGUNDOS == 10
    api.dependency_overrides[get_fabrica_provedor] = lambda: lambda _c, _k: ProvedorTravado()
    servico_ia.PRAZO_TESTE_SEGUNDOS = 0.2
    try:
        inicio = asyncio.get_running_loop().time()
        resposta = await client.post(_TESTE, headers=ana_configurada["headers"])
        duracao = asyncio.get_running_loop().time() - inicio
    finally:
        servico_ia.PRAZO_TESTE_SEGUNDOS = 10

    assert resposta.status_code == 502
    assert "indisponível" in resposta.json()["message"]
    assert duracao < 2


async def test_erro_inesperado_do_provedor_nao_vaza_a_chave_na_resposta(
    api: FastAPI,
    client: httpx.AsyncClient,
    ana_configurada: dict,
    fabrica: FabricaDeTeste,
    relogio: RelogioFalso,
) -> None:
    api.dependency_overrides[get_fabrica_provedor] = lambda: lambda _c, _k: ProvedorQueQuebra()

    resposta = await client.post(_TESTE, headers=ana_configurada["headers"])

    assert resposta.status_code == 502
    assert _CHAVE not in resposta.text


async def test_sexto_teste_no_minuto_responde_429_com_retry_after_e_nao_chama_o_provedor(
    client: httpx.AsyncClient, ana_configurada: dict, fabrica: FabricaDeTeste, relogio: RelogioFalso
) -> None:
    for _ in range(5):
        assert (await client.post(_TESTE, headers=ana_configurada["headers"])).status_code == 200
    relogio.agora += 20

    resposta = await client.post(_TESTE, headers=ana_configurada["headers"])

    assert resposta.status_code == 429
    assert resposta.headers["Retry-After"] == "40"
    assert "40 segundos" in resposta.json()["message"]
    assert fabrica.fake.testes == 5


async def test_limite_de_testes_e_por_usuario(
    client: httpx.AsyncClient,
    ana_configurada: dict,
    bruno: dict,
    relogio: RelogioFalso,
    fabrica: FabricaDeTeste,
) -> None:
    await _cadastrar(client, bruno["headers"])
    for _ in range(5):
        await client.post(_TESTE, headers=ana_configurada["headers"])

    resposta_bruno = await client.post(_TESTE, headers=bruno["headers"])

    assert resposta_bruno.status_code == 200


async def test_testes_com_falha_tambem_consomem_a_cota(
    client: httpx.AsyncClient, ana_configurada: dict, fabrica: FabricaDeTeste, relogio: RelogioFalso
) -> None:
    fabrica.fake.falha = ChaveRecusada()
    for _ in range(5):
        await client.post(_TESTE, headers=ana_configurada["headers"])

    resposta = await client.post(_TESTE, headers=ana_configurada["headers"])

    assert resposta.status_code == 429


async def test_teste_sem_configuracao_responde_404_sem_chamar_o_provedor(
    client: httpx.AsyncClient, ana: dict, fabrica: FabricaDeTeste, relogio: RelogioFalso
) -> None:
    resposta = await client.post(_TESTE, headers=ana["headers"])

    assert resposta.status_code == 404
    assert fabrica.fake.testes == 0


async def test_usuario_testa_so_a_propria_configuracao_e_nunca_a_de_outro(
    client: httpx.AsyncClient,
    ana_configurada: dict,
    bruno: dict,
    fabrica: FabricaDeTeste,
    relogio: RelogioFalso,
) -> None:
    resposta = await client.post(_TESTE, headers=bruno["headers"])

    assert resposta.status_code == 404
    assert fabrica.fake.testes == 0


async def test_teste_sem_token_responde_401(
    client: httpx.AsyncClient, fabrica: FabricaDeTeste, relogio: RelogioFalso
) -> None:
    resposta = await client.post(_TESTE)

    assert resposta.status_code == 401
    assert fabrica.fake.testes == 0


async def test_nenhum_log_contem_a_chave_ao_testar_com_sucesso_e_com_falha(
    client: httpx.AsyncClient,
    ana_configurada: dict,
    fabrica: FabricaDeTeste,
    relogio: RelogioFalso,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)

    await client.post(_TESTE, headers=ana_configurada["headers"])
    fabrica.fake.falha = ChaveRecusada()
    await client.post(_TESTE, headers=ana_configurada["headers"])

    texto = caplog.text + "".join(str(r.args) + str(r.exc_text) for r in caplog.records)
    assert _CHAVE not in texto
    logging.getLogger("app.ia").debug("canario-de-captura")
    assert "canario-de-captura" in caplog.text
