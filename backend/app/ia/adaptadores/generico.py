"""Provedor genérico: qualquer serviço no formato OpenAI (OpenRouter, Groq, Mistral...).

Reaproveita o adaptador OpenAI com o endereço informado pelo usuário. Toda chamada passa pelo
`ClienteSeguro`, que revalida o endereço (HTTPS, só IP público) a cada uso e não segue
redirecionamento; por isso um nome que passe a resolver para a rede interna depois do cadastro é
recusado no uso.
"""

from urllib.parse import urlsplit

from app.ia.adaptadores.openai import ProvedorOpenAI
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.ssrf import EnderecoNaoPermitido

_CAMINHO_CHAT = "/chat/completions"
# Nome do limite aceito pela maioria dos serviços compatíveis (a OpenAI usa outro).
_PARAMETRO_LIMITE_COMPATIVEL = "max_tokens"


def montar_url_chat(endereco_base: str) -> str:
    """Devolve a URL de `/chat/completions` do endereço base, ou recusa o endereço.

    Recusa o que não for HTTPS e o que trouxer credenciais, query ou fragmento: a query faria o
    caminho do chat ficar depois dela, e credenciais na URL vazariam em registros. As mensagens
    não ecoam o valor recebido.
    """
    partes = urlsplit(endereco_base.strip())
    if partes.scheme != "https":
        raise EnderecoNaoPermitido("O endereço do provedor deve usar HTTPS.")
    if not partes.hostname:
        raise EnderecoNaoPermitido(
            "Endereço do provedor inválido: informe uma URL no formato https://servidor/..."
        )
    if partes.username is not None or partes.password is not None:
        raise EnderecoNaoPermitido("O endereço do provedor não pode conter usuário e senha.")
    if partes.query or partes.fragment:
        raise EnderecoNaoPermitido(
            "O endereço do provedor não pode conter parâmetros (?) nem fragmento (#)."
        )
    return f"https://{partes.netloc}{partes.path.rstrip('/')}{_CAMINHO_CHAT}"


def criar_provedor_generico(
    *, cliente: ClienteSeguro, endereco_base: str, chave: str, modelo: str
) -> ProvedorOpenAI:
    """Adaptador no formato OpenAI apontado para o endereço do usuário."""
    return ProvedorOpenAI(
        cliente=cliente,
        chave=chave,
        modelo=modelo,
        url=montar_url_chat(endereco_base),
        parametro_limite=_PARAMETRO_LIMITE_COMPATIVEL,
    )
