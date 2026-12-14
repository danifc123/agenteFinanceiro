"""Cliente HTTP único dos provedores (D5): conecta no IP validado e nunca segue redirecionamento."""

import asyncio
import json
import time

import httpx
import pytest

from app.exceptions import ProvedorIndisponivel
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.ssrf import EnderecoNaoPermitido

_SEGREDO = "sk-segredo-que-nunca-pode-aparecer"


def _resolvedor(*ips: str):
    async def resolver(host: str, porta: int) -> list[str]:
        return list(ips)

    return resolver


def _cliente(handler, *ips: str) -> ClienteSeguro:
    return ClienteSeguro(
        resolver=_resolvedor(*(ips or ("93.184.216.34",))),
        transport=httpx.MockTransport(handler),
    )


async def test_conecta_no_ip_validado_mantendo_host_sni_caminho_e_cabecalhos() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return httpx.Response(200, json={"ok": True})

    cliente = _cliente(handler)

    resposta = await cliente.post_json(
        "https://api.exemplo.com/v1/chat?versao=2",
        headers={"Authorization": f"Bearer {_SEGREDO}"},
        corpo={"pergunta": "oi"},
        prazo_segundos=5,
    )

    assert resposta.json() == {"ok": True}
    requisicao = recebidas[0]
    assert requisicao.method == "POST"
    assert requisicao.url.host == "93.184.216.34"
    assert requisicao.url.path == "/v1/chat"
    assert requisicao.url.query == b"versao=2"
    assert requisicao.headers["Host"] == "api.exemplo.com"
    assert requisicao.extensions["sni_hostname"] == "api.exemplo.com"
    assert requisicao.headers["Authorization"] == f"Bearer {_SEGREDO}"
    assert json.loads(requisicao.content) == {"pergunta": "oi"}


async def test_porta_diferente_da_padrao_aparece_no_host_e_na_conexao() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return httpx.Response(200)

    await _cliente(handler).post_json(
        "https://api.exemplo.com:8443/v1", headers={}, corpo={}, prazo_segundos=5
    )

    assert recebidas[0].url.port == 8443
    assert recebidas[0].headers["Host"] == "api.exemplo.com:8443"


async def test_ip_v6_publico_e_conectado_entre_colchetes() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return httpx.Response(200)

    await _cliente(handler, "2606:2800:220:1:248:1893:25c8:1946").post_json(
        "https://api.exemplo.com/v1", headers={}, corpo={}, prazo_segundos=5
    )

    assert recebidas[0].url.host == "2606:2800:220:1:248:1893:25c8:1946"


async def test_credenciais_na_url_nao_viram_cabecalho_de_autenticacao() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return httpx.Response(200)

    await _cliente(handler).post_json(
        "https://usuario:senha@api.exemplo.com/v1", headers={}, corpo={}, prazo_segundos=5
    )

    assert "Authorization" not in recebidas[0].headers
    assert b"senha" not in recebidas[0].url.raw_path


async def test_endereco_interno_e_recusado_sem_chamar_a_rede() -> None:
    chamadas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        return httpx.Response(200)

    with pytest.raises(EnderecoNaoPermitido):
        await _cliente(handler, "10.0.0.5").post_json(
            "https://api.exemplo.com/v1", headers={}, corpo={}, prazo_segundos=5
        )

    assert chamadas == []


async def test_redirecionamento_nao_e_seguido_e_vira_falha_do_provedor() -> None:
    chamadas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        return httpx.Response(302, headers={"Location": "https://10.0.0.5/interno"})

    with pytest.raises(ProvedorIndisponivel) as erro:
        await _cliente(handler).post_json(
            "https://api.exemplo.com/v1", headers={}, corpo={}, prazo_segundos=5
        )

    assert len(chamadas) == 1
    assert "10.0.0.5" not in erro.value.mensagem


async def test_prazo_total_esgotado_vira_provedor_indisponivel_dentro_do_prazo() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(5)
        return httpx.Response(200)

    inicio = time.monotonic()
    with pytest.raises(ProvedorIndisponivel):
        await _cliente(handler).post_json(
            "https://api.exemplo.com/v1", headers={}, corpo={}, prazo_segundos=0.1
        )

    assert time.monotonic() - inicio < 2


async def test_falha_de_conexao_vira_provedor_indisponivel_sem_vazar_url_nem_cabecalhos() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"falhou {request.url} {request.headers['Authorization']}")

    with pytest.raises(ProvedorIndisponivel) as erro:
        await _cliente(handler).post_json(
            "https://api.exemplo.com/v1",
            headers={"Authorization": f"Bearer {_SEGREDO}"},
            corpo={},
            prazo_segundos=5,
        )

    assert _SEGREDO not in erro.value.mensagem
    assert "api.exemplo.com" not in erro.value.mensagem
    assert "93.184.216.34" not in erro.value.mensagem


async def test_cliente_httpx_e_criado_sem_redirecionamento_e_sem_proxy_do_ambiente(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    capturado: dict = {}
    original = httpx.AsyncClient

    class ClienteEspiao(original):  # type: ignore[valid-type, misc]
        def __init__(self, **kwargs) -> None:
            capturado.update(kwargs)
            super().__init__(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", ClienteEspiao)

    await _cliente(lambda request: httpx.Response(200)).post_json(
        "https://api.exemplo.com/v1", headers={}, corpo={}, prazo_segundos=5
    )

    assert capturado["follow_redirects"] is False
    assert capturado["trust_env"] is False


async def test_resposta_maior_que_o_limite_e_cortada_sem_ler_tudo_para_a_memoria() -> None:
    """Regressão (8.5): um provedor malicioso não pode esgotar a memória do servidor."""
    lidos = 0

    async def corpo_infinito():
        nonlocal lidos
        while True:
            lidos += 1024 * 1024
            yield b"x" * (1024 * 1024)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=corpo_infinito())

    cliente = _cliente(handler)

    with pytest.raises(ProvedorIndisponivel) as erro:
        await cliente.post_json(
            "https://api.exemplo.com/v1/chat", headers={}, corpo={}, prazo_segundos=5
        )

    assert "grande" in erro.value.mensagem
    assert lidos <= 4 * 1024 * 1024  # parou logo depois do limite, não consumiu o fluxo todo


async def test_resposta_dentro_do_limite_continua_legivel_com_status_e_cabecalhos() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"erro": "limite"}, headers={"retry-after": "7"})

    cliente = _cliente(handler)

    resposta = await cliente.post_json(
        "https://api.exemplo.com/v1/chat", headers={}, corpo={}, prazo_segundos=5
    )

    assert resposta.status_code == 429
    assert resposta.headers["retry-after"] == "7"
    assert resposta.json() == {"erro": "limite"}


async def test_bomba_gzip_pequena_no_fio_e_enorme_descomprimida_tambem_e_recusada() -> None:
    import gzip

    bomba = gzip.compress(b"0" * (50 * 1024 * 1024))  # ~50 KB no fio, 50 MiB descomprimida

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=bomba, headers={"content-encoding": "gzip"})

    cliente = _cliente(handler)

    with pytest.raises(ProvedorIndisponivel):
        await cliente.post_json(
            "https://api.exemplo.com/v1/chat", headers={}, corpo={}, prazo_segundos=5
        )


async def test_resposta_comprimida_dentro_do_limite_e_entregue_decodificada() -> None:
    import gzip

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, content=gzip.compress(b'{"ok": true}'), headers={"content-encoding": "gzip"}
        )

    cliente = _cliente(handler)

    resposta = await cliente.post_json(
        "https://api.exemplo.com/v1/chat", headers={}, corpo={}, prazo_segundos=5
    )

    assert resposta.json() == {"ok": True}
