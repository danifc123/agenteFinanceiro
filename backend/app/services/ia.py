"""Regras de negócio da configuração de IA do usuário."""

import asyncio
import uuid
from datetime import UTC, datetime

from app.exceptions import ErroDominio, ErroNegocio, NaoEncontrado, ProvedorIndisponivel
from app.ia.adaptadores.generico import montar_url_chat
from app.ia.criptografia import CofreDeChaves
from app.ia.fabrica import FabricaDeProvedor
from app.ia.limite import LimitadorDeUso
from app.ia.ssrf import Resolvedor, resolver_dns, validar_endereco
from app.models import ConfiguracaoIA
from app.models.enums import TipoProvedorIA
from app.repositories.configuracao_ia import ConfiguracaoIARepository
from app.schemas.ia import ConfiguracaoIARequest

# Prazo máximo, em segundos, do teste da chave (spec: termina em até 10 segundos).
PRAZO_TESTE_SEGUNDOS: float = 10
_QUANTIDADE_FINAL_VISIVEL = 4
# Chaves curtas não mostram final: 4 caracteres seriam grande parte da chave.
_TAMANHO_MINIMO_PARA_MOSTRAR_FINAL = 8
_MENSAGEM_SEM_CONSENTIMENTO = (
    "É preciso confirmar o consentimento de envio dos dados ao provedor de IA (consentimento)."
)


class ConfiguracaoIAService:
    def __init__(
        self,
        repo: ConfiguracaoIARepository,
        cofre: CofreDeChaves,
        resolver: Resolvedor = resolver_dns,
    ) -> None:
        self._repo = repo
        self._cofre = cofre
        self._resolver = resolver

    async def cadastrar(
        self, usuario_id: uuid.UUID, request: ConfiguracaoIARequest
    ) -> ConfiguracaoIA:
        """Cadastra a configuração do usuário; recusa se ele já tiver uma."""
        await self._validar(request)
        if await self._repo.obter_por_usuario(usuario_id) is not None:
            raise ErroNegocio(
                "Já existe uma configuração de IA; só é permitida uma configuração por usuário. "
                "Use a substituição para alterá-la."
            )
        configuracao = ConfiguracaoIA(usuario_id=usuario_id)
        self._preencher(configuracao, request)
        return await self._repo.inserir(configuracao)

    async def obter(self, usuario_id: uuid.UUID) -> ConfiguracaoIA:
        """Devolve a configuração do próprio usuário ou levanta NaoEncontrado."""
        configuracao = await self._repo.obter_por_usuario(usuario_id)
        if configuracao is None:
            raise NaoEncontrado("Nenhuma configuração de IA cadastrada.")
        return configuracao

    async def remover(self, usuario_id: uuid.UUID) -> None:
        """Apaga a configuração (e a chave cifrada); isso revoga o consentimento."""
        await self._repo.excluir(await self.obter(usuario_id))

    async def substituir(
        self, usuario_id: uuid.UUID, request: ConfiguracaoIARequest
    ) -> ConfiguracaoIA:
        """Troca todos os campos da configuração. Exige consentimento confirmado de novo.

        Qualquer recusa deixa a configuração anterior intacta (nada é alterado antes de validar).
        """
        configuracao = await self.obter(usuario_id)
        await self._validar(request)
        self._preencher(configuracao, request)
        await self._repo.atualizar(configuracao)
        return configuracao

    def _preencher(self, configuracao: ConfiguracaoIA, request: ConfiguracaoIARequest) -> None:
        chave = request.chave_api.get_secret_value()
        agora = datetime.now(UTC)
        configuracao.chave_criptografada = self._cofre.cifrar(chave)
        configuracao.chave_final4 = _final_da_chave(chave)
        configuracao.consentimento_em = agora
        configuracao.endereco_base = request.endereco_base
        configuracao.modelo = request.modelo
        configuracao.provedor = request.provedor

    async def _validar(self, request: ConfiguracaoIARequest) -> None:
        """Consentimento e endereço seguro. Defesa em profundidade: o schema já checa o primeiro."""
        if not request.consentimento:
            raise ErroNegocio(_MENSAGEM_SEM_CONSENTIMENTO)
        if request.provedor is TipoProvedorIA.Generico and request.endereco_base is not None:
            montar_url_chat(request.endereco_base)
            await validar_endereco(request.endereco_base, self._resolver)


def _final_da_chave(chave: str) -> str:
    if len(chave) < _TAMANHO_MINIMO_PARA_MOSTRAR_FINAL:
        return ""
    return chave[-_QUANTIDADE_FINAL_VISIVEL:]


class TesteChaveService:
    """Testa a chave cadastrada do usuário chamando o provedor, com limite de uso e prazo."""

    def __init__(
        self,
        repo: ConfiguracaoIARepository,
        cofre: CofreDeChaves,
        fabrica: FabricaDeProvedor,
        limitador: LimitadorDeUso,
    ) -> None:
        self._repo = repo
        self._cofre = cofre
        self._fabrica = fabrica
        self._limitador = limitador

    async def testar(self, usuario_id: uuid.UUID) -> None:
        """Valida a chave do próprio usuário no provedor.

        Levanta NaoEncontrado (sem configuração), LimiteExcedido (mais de 5 por minuto; o provedor
        não é chamado), ChaveRecusada, LimiteDoProvedor ou ProvedorIndisponivel (inclui passar de
        10 segundos). Todo teste que chega ao provedor consome cota, deu certo ou não.
        """
        configuracao = await self._repo.obter_por_usuario(usuario_id)
        if configuracao is None:
            raise NaoEncontrado("Nenhuma configuração de IA cadastrada.")
        self._limitador.registrar(usuario_id)
        chave = self._cofre.decifrar(configuracao.chave_criptografada)
        provedor = self._fabrica(configuracao, chave)
        try:
            async with asyncio.timeout(PRAZO_TESTE_SEGUNDOS):
                await provedor.testar()
        except ErroDominio:
            raise
        except Exception:
            # Fronteira de I/O: um erro inesperado do adaptador pode trazer a chave no texto
            # (cabeçalho, URL). Descartamos a causa de propósito e devolvemos erro genérico.
            raise ProvedorIndisponivel from None
