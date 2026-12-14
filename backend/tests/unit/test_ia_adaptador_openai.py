"""Adaptador OpenAI (chat completions) com transporte simulado."""

import json

import httpx
import pytest

from app.exceptions import (
    ChaveRecusada,
    ErroNegocio,
    LimiteDoProvedor,
    ProvedorIndisponivel,
)
from app.ia.adaptadores.openai import ProvedorOpenAI
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.provedor import MensagemIA

_CHAVE = "sk-proj-chave-secreta-QQQQ7777"


async def _resolver(host: str, porta: int) -> list[str]:
    return ["104.18.7.192"]


def _provedor(handler, modelo: str = "modelo-de-teste") -> ProvedorOpenAI:
    cliente = ClienteSeguro(resolver=_resolver, transport=httpx.MockTransport(handler))
    return ProvedorOpenAI(cliente=cliente, chave=_CHAVE, modelo=modelo)


def _resposta_ok(conteudo: object = "ok") -> httpx.Response:
    return httpx.Response(
        200, json={"choices": [{"index": 0, "message": {"role": "assistant", "content": conteudo}}]}
    )


_MENSAGENS = [
    MensagemIA(papel="user", conteudo="Quanto gastei?"),
    MensagemIA(papel="assistant", conteudo="R$ 10."),
    MensagemIA(papel="user", conteudo="E em março?"),
]


async def test_requisicao_tem_endereco_cabecalhos_e_corpo_no_formato_da_api() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return _resposta_ok()

    await _provedor(handler).completar(sistema="Você é um assistente.", mensagens=_MENSAGENS)

    requisicao = recebidas[0]
    assert requisicao.method == "POST"
    assert requisicao.headers["Host"] == "api.openai.com"
    assert requisicao.url.path == "/v1/chat/completions"
    assert requisicao.headers["Authorization"] == f"Bearer {_CHAVE}"
    assert requisicao.headers["Content-Type"] == "application/json"
    corpo = json.loads(requisicao.content)
    assert corpo["model"] == "modelo-de-teste"
    assert corpo["max_completion_tokens"] > 0
    assert "max_tokens" not in corpo
    assert corpo["messages"] == [
        {"role": "system", "content": "Você é um assistente."},
        {"role": "user", "content": "Quanto gastei?"},
        {"role": "assistant", "content": "R$ 10."},
        {"role": "user", "content": "E em março?"},
    ]
    assert not corpo.get("stream")


async def test_resposta_devolve_o_texto_da_primeira_escolha() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": "Primeira."}},
                    {"message": {"role": "assistant", "content": "Segunda."}},
                ]
            },
        )

    assert await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS) == "Primeira."


@pytest.mark.parametrize(
    "corpo",
    [
        {"choices": []},
        {"choices": [{"message": {"content": None}}]},
        {"choices": [{"message": {"content": ""}}]},
        {"choices": [{"message": {"content": 123}}]},
        {"choices": [{}]},
        {"choices": "x"},
        {"outro": 1},
        ["lista"],
    ],
)
async def test_resposta_sem_texto_ou_em_formato_inesperado_vira_provedor_indisponivel(
    corpo: object,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=corpo)

    with pytest.raises(ProvedorIndisponivel):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


async def test_resposta_que_nao_e_json_vira_provedor_indisponivel() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"<html>erro</html>")

    with pytest.raises(ProvedorIndisponivel):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [401, 403])
async def test_chave_recusada_pelo_provedor(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"error": {"code": "invalid_api_key"}})

    with pytest.raises(ChaveRecusada):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


async def test_limite_do_provedor_no_429() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": {"code": "insufficient_quota"}})

    with pytest.raises(LimiteDoProvedor):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [500, 502, 503])
async def test_erro_de_servidor_do_provedor_vira_indisponivel(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status)

    with pytest.raises(ProvedorIndisponivel):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [400, 404, 422])
async def test_pedido_recusado_orienta_a_conferir_o_modelo_sem_ecoar_o_corpo(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"error": {"message": f"eco {_CHAVE}"}})

    with pytest.raises(ErroNegocio) as erro:
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)

    assert "modelo" in erro.value.mensagem
    assert _CHAVE not in erro.value.mensagem


async def test_falha_de_conexao_vira_indisponivel_sem_a_chave() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"falhou com {request.headers['Authorization']}")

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


async def test_testar_faz_uma_chamada_minima_e_aceita_a_chave() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return _resposta_ok()

    await _provedor(handler).testar()

    assert len(recebidas) == 1
    corpo = json.loads(recebidas[0].content)
    assert corpo["max_completion_tokens"] <= 32
    assert [m["role"] for m in corpo["messages"]] == ["system", "user"]


async def test_testar_aceita_resposta_sem_texto_de_modelo_de_raciocinio() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"choices": [{"finish_reason": "length", "message": {"content": ""}}]}
        )

    await _provedor(handler).testar()


async def test_testar_com_chave_recusada_levanta_chave_recusada() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401)

    with pytest.raises(ChaveRecusada):
        await _provedor(handler).testar()


def test_fabrica_devolve_o_adaptador_openai_para_a_configuracao_openai() -> None:
    from app.ia.fabrica import criar_provedor
    from app.models import ConfiguracaoIA
    from app.models.enums import TipoProvedorIA

    configuracao = ConfiguracaoIA(provedor=TipoProvedorIA.OpenAI, modelo="m")

    assert isinstance(criar_provedor(configuracao, _CHAVE), ProvedorOpenAI)
