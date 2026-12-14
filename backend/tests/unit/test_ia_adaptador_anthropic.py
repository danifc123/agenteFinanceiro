"""Adaptador Anthropic com transporte simulado (design D3: httpx direto, sem SDK)."""

import json

import httpx
import pytest

from app.exceptions import (
    ChaveRecusada,
    ErroNegocio,
    LimiteDoProvedor,
    ProvedorIndisponivel,
)
from app.ia.adaptadores.anthropic import ProvedorAnthropic
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.provedor import MensagemIA

_CHAVE = "sk-ant-chave-secreta-ZZZZ9999"


async def _resolver(host: str, porta: int) -> list[str]:
    return ["160.79.104.10"]


def _provedor(handler, modelo: str = "modelo-de-teste") -> ProvedorAnthropic:
    cliente = ClienteSeguro(resolver=_resolver, transport=httpx.MockTransport(handler))
    return ProvedorAnthropic(cliente=cliente, chave=_CHAVE, modelo=modelo)


def _resposta_ok(*blocos: dict) -> httpx.Response:
    return httpx.Response(200, json={"content": list(blocos), "role": "assistant"})


_MENSAGENS = [
    MensagemIA(papel="user", conteudo="Quanto gastei?"),
    MensagemIA(papel="assistant", conteudo="R$ 10."),
    MensagemIA(papel="user", conteudo="E em março?"),
]


async def test_requisicao_tem_endereco_cabecalhos_e_corpo_no_formato_da_api() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return _resposta_ok({"type": "text", "text": "ok"})

    await _provedor(handler).completar(sistema="Você é um assistente.", mensagens=_MENSAGENS)

    requisicao = recebidas[0]
    assert requisicao.method == "POST"
    assert requisicao.headers["Host"] == "api.anthropic.com"
    assert requisicao.url.path == "/v1/messages"
    assert requisicao.headers["Authorization"] == f"Bearer {_CHAVE}"
    assert requisicao.headers["anthropic-version"] == "2026-10-21"
    assert requisicao.headers["Content-Type"] == "application/json"
    corpo = json.loads(requisicao.content)
    assert corpo["model"] == "modelo-de-teste"
    assert corpo["system"] == "Você é um assistente."
    assert corpo["max_tokens"] > 0
    assert corpo["messages"] == [
        {"role": "user", "content": "Quanto gastei?"},
        {"role": "assistant", "content": "R$ 10."},
        {"role": "user", "content": "E em março?"},
    ]
    assert not corpo.get("stream")


async def test_resposta_junta_os_blocos_de_texto_e_ignora_os_outros() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return _resposta_ok(
            {"type": "thinking", "thinking": "pensando"},
            {"type": "text", "text": "Primeira parte. "},
            {"type": "text", "text": "Segunda parte."},
        )

    texto = await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)

    assert texto == "Primeira parte. Segunda parte."


@pytest.mark.parametrize(
    "corpo",
    [{"content": []}, {"content": [{"type": "tool_use"}]}, {"outro": 1}, ["lista"], "texto"],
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
        return httpx.Response(status, json={"error": {"type": "authentication_error"}})

    with pytest.raises(ChaveRecusada):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


async def test_limite_do_provedor_no_429() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"error": {"type": "rate_limit_error"}})

    with pytest.raises(LimiteDoProvedor):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [500, 502, 503, 529])
async def test_erro_de_servidor_do_provedor_vira_indisponivel(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"error": {"type": "api_error"}})

    with pytest.raises(ProvedorIndisponivel):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


@pytest.mark.parametrize("status", [400, 404, 422])
async def test_pedido_recusado_orienta_a_conferir_o_modelo_sem_ecoar_o_corpo(status: int) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, json={"error": {"message": f"eco {_CHAVE}"}})

    with pytest.raises(ErroNegocio) as erro:
        await _provedor(handler, modelo="modelo-que-nao-existe").completar(
            sistema="s", mensagens=_MENSAGENS
        )

    assert "modelo" in erro.value.mensagem
    assert _CHAVE not in erro.value.mensagem


async def test_status_inesperado_vira_indisponivel() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(418)

    with pytest.raises(ProvedorIndisponivel):
        await _provedor(handler).completar(sistema="s", mensagens=_MENSAGENS)


async def test_tempo_esgotado_ou_falha_de_conexao_vira_indisponivel_sem_a_chave() -> None:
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
        return _resposta_ok({"type": "text", "text": "ok"})

    await _provedor(handler).testar()

    assert len(recebidas) == 1
    corpo = json.loads(recebidas[0].content)
    assert corpo["max_tokens"] <= 16
    assert len(corpo["messages"]) == 1


async def test_testar_com_chave_recusada_levanta_chave_recusada() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401)

    with pytest.raises(ChaveRecusada):
        await _provedor(handler).testar()


def test_fabrica_devolve_o_adaptador_anthropic_para_a_configuracao_anthropic() -> None:
    from app.ia.fabrica import criar_provedor
    from app.models import ConfiguracaoIA
    from app.models.enums import TipoProvedorIA

    configuracao = ConfiguracaoIA(provedor=TipoProvedorIA.Anthropic, modelo="m")

    assert isinstance(criar_provedor(configuracao, _CHAVE), ProvedorAnthropic)


async def test_testar_aceita_resposta_2xx_sem_bloco_de_texto() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"content": [{"type": "thinking", "thinking": "..."}]})

    await _provedor(handler).testar()
