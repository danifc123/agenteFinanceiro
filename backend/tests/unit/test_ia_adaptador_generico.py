"""Provedor genérico: formato OpenAI no endereço do usuário, sempre pela guarda de SSRF."""

import json

import httpx
import pytest

from app.exceptions import ErroNegocio, ProvedorIndisponivel
from app.ia.adaptadores.generico import criar_provedor_generico, montar_url_chat
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.provedor import MensagemIA
from app.ia.ssrf import EnderecoNaoPermitido

_CHAVE = "gsk-chave-do-servico-generico-5555"
_MENSAGENS = [MensagemIA(papel="user", conteudo="Oi")]


class ResolvedorMutavel:
    """Resolvedor cujo resultado muda no tempo, para simular DNS que passa a apontar p/ dentro."""

    def __init__(self, *ips: str) -> None:
        self.ips = list(ips)

    async def __call__(self, host: str, porta: int) -> list[str]:
        return list(self.ips)


def _provedor(handler, endereco: str, resolvedor: ResolvedorMutavel):
    cliente = ClienteSeguro(resolver=resolvedor, transport=httpx.MockTransport(handler))
    return criar_provedor_generico(
        cliente=cliente, endereco_base=endereco, chave=_CHAVE, modelo="modelo-x"
    )


def _ok(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})


@pytest.mark.parametrize(
    ("endereco", "esperado"),
    [
        ("https://api.exemplo.com/v1", "https://api.exemplo.com/v1/chat/completions"),
        ("https://api.exemplo.com/v1/", "https://api.exemplo.com/v1/chat/completions"),
        ("https://api.exemplo.com", "https://api.exemplo.com/chat/completions"),
        (
            "https://api.exemplo.com:8443/openai/v1",
            "https://api.exemplo.com:8443/openai/v1/chat/completions",
        ),
    ],
)
def test_url_do_chat_e_o_endereco_base_mais_chat_completions(endereco: str, esperado: str) -> None:
    assert montar_url_chat(endereco) == esperado


@pytest.mark.parametrize(
    "endereco",
    [
        "https://api.exemplo.com/v1?key=segredo",
        "https://api.exemplo.com/v1#parte",
        "https://usuario:p4ss-unica-77@api.exemplo.com/v1",
    ],
)
def test_endereco_com_query_fragmento_ou_credenciais_e_recusado_sem_ecoar_o_valor(
    endereco: str,
) -> None:
    with pytest.raises(EnderecoNaoPermitido) as erro:
        montar_url_chat(endereco)

    assert "segredo" not in erro.value.mensagem
    assert "p4ss-unica-77" not in erro.value.mensagem


async def test_requisicao_vai_ao_endereco_do_usuario_no_formato_openai_com_max_tokens() -> None:
    recebidas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        recebidas.append(request)
        return _ok(request)

    provedor = _provedor(handler, "https://api.exemplo.com/v1", ResolvedorMutavel("93.184.216.34"))

    assert await provedor.completar(sistema="Persona.", mensagens=_MENSAGENS) == "ok"

    requisicao = recebidas[0]
    assert requisicao.headers["Host"] == "api.exemplo.com"
    assert requisicao.url.path == "/v1/chat/completions"
    assert requisicao.headers["Authorization"] == f"Bearer {_CHAVE}"
    corpo = json.loads(requisicao.content)
    assert corpo["model"] == "modelo-x"
    assert corpo["max_tokens"] > 0
    assert "max_completion_tokens" not in corpo
    assert corpo["messages"][0] == {"role": "system", "content": "Persona."}


@pytest.mark.parametrize("ip", ["127.0.0.1", "10.0.0.5", "169.254.169.254", "192.168.0.10"])
async def test_endereco_interno_e_recusado_no_teste_e_na_conversa_sem_chamar_a_rede(
    ip: str,
) -> None:
    chamadas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        return _ok(request)

    provedor = _provedor(handler, "https://api.exemplo.com/v1", ResolvedorMutavel(ip))

    with pytest.raises(EnderecoNaoPermitido, match="rede interna"):
        await provedor.testar()
    with pytest.raises(EnderecoNaoPermitido, match="rede interna"):
        await provedor.completar(sistema="s", mensagens=_MENSAGENS)

    assert chamadas == []


@pytest.mark.parametrize("endereco", ["http://api.exemplo.com/v1", "ftp://api.exemplo.com"])
def test_endereco_sem_https_e_recusado_dizendo_que_precisa_de_https(endereco: str) -> None:
    with pytest.raises(EnderecoNaoPermitido, match="HTTPS"):
        montar_url_chat(endereco)


async def test_endereco_que_passa_a_resolver_para_rede_interna_depois_e_recusado() -> None:
    chamadas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        return _ok(request)

    resolvedor = ResolvedorMutavel("93.184.216.34")
    provedor = _provedor(handler, "https://api.exemplo.com/v1", resolvedor)
    assert await provedor.completar(sistema="s", mensagens=_MENSAGENS) == "ok"

    resolvedor.ips = ["10.0.0.5"]  # o dono do domínio troca o DNS depois do cadastro

    with pytest.raises(EnderecoNaoPermitido, match="rede interna"):
        await provedor.completar(sistema="s", mensagens=_MENSAGENS)
    with pytest.raises(EnderecoNaoPermitido):
        await provedor.testar()
    assert len(chamadas) == 1


async def test_redirecionamento_para_a_rede_interna_nao_e_seguido_e_informa_falha() -> None:
    chamadas: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        chamadas.append(request)
        return httpx.Response(302, headers={"Location": "https://10.0.0.5/interno"})

    provedor = _provedor(handler, "https://api.exemplo.com/v1", ResolvedorMutavel("93.184.216.34"))

    with pytest.raises(ProvedorIndisponivel) as erro:
        await provedor.completar(sistema="s", mensagens=_MENSAGENS)

    assert len(chamadas) == 1
    assert chamadas[0].url.host == "93.184.216.34"
    assert "10.0.0.5" not in erro.value.mensagem
    assert _CHAVE not in erro.value.mensagem


async def test_redirecionamento_tambem_e_recusado_no_teste_da_chave() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(307, headers={"Location": "https://169.254.169.254/"})

    provedor = _provedor(handler, "https://api.exemplo.com/v1", ResolvedorMutavel("93.184.216.34"))

    with pytest.raises(ProvedorIndisponivel):
        await provedor.testar()


def test_fabrica_exige_o_endereco_no_provedor_generico() -> None:
    from app.ia.fabrica import criar_provedor
    from app.models import ConfiguracaoIA
    from app.models.enums import TipoProvedorIA

    configuracao = ConfiguracaoIA(provedor=TipoProvedorIA.Generico, modelo="m", endereco_base=None)

    with pytest.raises(ErroNegocio, match="endereço"):
        criar_provedor(configuracao, _CHAVE)


def test_fabrica_devolve_o_adaptador_generico_com_o_endereco_do_usuario() -> None:
    from app.ia.adaptadores.openai import ProvedorOpenAI
    from app.ia.fabrica import criar_provedor
    from app.models import ConfiguracaoIA
    from app.models.enums import TipoProvedorIA

    configuracao = ConfiguracaoIA(
        provedor=TipoProvedorIA.Generico, modelo="m", endereco_base="https://api.exemplo.com/v1"
    )

    assert isinstance(criar_provedor(configuracao, _CHAVE), ProvedorOpenAI)
