"""Escolha do adaptador de provedor a partir da configuração do usuário."""

from collections.abc import Callable

from app.exceptions import ErroNegocio
from app.ia.adaptadores.anthropic import ProvedorAnthropic
from app.ia.adaptadores.generico import criar_provedor_generico
from app.ia.adaptadores.google import ProvedorGoogle
from app.ia.adaptadores.openai import ProvedorOpenAI
from app.ia.cliente_seguro import ClienteSeguro
from app.ia.provedor import ProvedorIA
from app.models import ConfiguracaoIA
from app.models.enums import TipoProvedorIA

# (configuração salva, chave decifrada) -> adaptador pronto para uso.
FabricaDeProvedor = Callable[[ConfiguracaoIA, str], ProvedorIA]


def criar_provedor(configuracao: ConfiguracaoIA, chave: str) -> ProvedorIA:
    """Devolve o adaptador do provedor da configuração."""
    if configuracao.provedor is TipoProvedorIA.Anthropic:
        return ProvedorAnthropic(cliente=ClienteSeguro(), chave=chave, modelo=configuracao.modelo)
    if configuracao.provedor is TipoProvedorIA.OpenAI:
        return ProvedorOpenAI(cliente=ClienteSeguro(), chave=chave, modelo=configuracao.modelo)
    if configuracao.provedor is TipoProvedorIA.Google:
        return ProvedorGoogle(cliente=ClienteSeguro(), chave=chave, modelo=configuracao.modelo)
    if configuracao.provedor is TipoProvedorIA.Generico:
        if not configuracao.endereco_base:
            raise ErroNegocio(
                "O provedor genérico não tem endereço base configurado; "
                "substitua a configuração informando o endereço."
            )
        return criar_provedor_generico(
            cliente=ClienteSeguro(),
            endereco_base=configuracao.endereco_base,
            chave=chave,
            modelo=configuracao.modelo,
        )
    raise NotImplementedError(
        f"Adaptador do provedor {configuracao.provedor.name} ainda não implementado."
    )
