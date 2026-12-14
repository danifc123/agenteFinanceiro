"""Regras da meta de aposentadoria: idade calculada e limites dos campos."""

import uuid
from datetime import date
from decimal import Decimal

from app.exceptions import ErroNegocio, ErroValidacao, NaoEncontrado
from app.models import MetaAposentadoria
from app.repositories.meta import MetaRepository
from app.schemas.meta import MetaAposentadoriaRequest

IDADE_ATUAL_MINIMA = 18
IDADE_ATUAL_MAXIMA = 80
IDADE_DESEJADA_MAXIMA = 100


def calcular_idade(nascimento: date, hoje: date) -> int:
    """Idade em anos completos em `hoje`.

    Quem nasceu em 29 de fevereiro faz aniversário em 1º de março nos anos comuns.
    """
    ainda_nao_fez_aniversario = (hoje.month, hoje.day) < (nascimento.month, nascimento.day)
    return hoje.year - nascimento.year - int(ainda_nao_fez_aniversario)


def validar_meta(nascimento: date, idade_desejada: int, renda_mensal: Decimal, hoje: date) -> None:
    """Levanta `ErroValidacao` (422) se a meta violar alguma regra; a mensagem diz a regra."""
    if nascimento > hoje:
        raise ErroValidacao(
            f"A data de nascimento não pode estar no futuro (recebido: {nascimento.isoformat()})."
        )
    idade_atual = calcular_idade(nascimento, hoje)
    if not IDADE_ATUAL_MINIMA <= idade_atual <= IDADE_ATUAL_MAXIMA:
        raise ErroValidacao(
            f"A idade atual deve estar entre {IDADE_ATUAL_MINIMA} e {IDADE_ATUAL_MAXIMA} anos "
            f"(calculada: {idade_atual})."
        )
    if idade_desejada > IDADE_DESEJADA_MAXIMA:
        raise ErroValidacao(
            f"A idade desejada para se aposentar deve ser de no máximo {IDADE_DESEJADA_MAXIMA} "
            f"anos (recebido: {idade_desejada})."
        )
    if idade_desejada <= idade_atual:
        raise ErroValidacao(
            f"A idade desejada ({idade_desejada}) deve ser maior que a idade atual ({idade_atual})."
        )
    if renda_mensal <= 0:
        raise ErroValidacao(
            f"A renda mensal desejada deve ser maior que zero (recebido: {renda_mensal})."
        )


class MetaService:
    """Cadastro, consulta, atualização e remoção da meta do próprio usuário.

    `hoje` é injetado para o cálculo da idade ser determinístico nos testes.
    """

    def __init__(self, repo: MetaRepository, hoje: date) -> None:
        self._repo = repo
        self._hoje = hoje

    def idade_atual(self, meta: MetaAposentadoria) -> int:
        """Idade em anos completos hoje, calculada da data de nascimento."""
        return calcular_idade(meta.data_nascimento, self._hoje)

    async def apagar(self, usuario_id: uuid.UUID) -> None:
        await self._repo.excluir(await self.obter(usuario_id))

    async def atualizar(
        self, usuario_id: uuid.UUID, request: MetaAposentadoriaRequest
    ) -> MetaAposentadoria:
        """Substitui os três campos da meta; se algum for inválido, a anterior continua."""
        meta = await self.obter(usuario_id)
        self._validar(request)
        self._preencher(meta, request)
        await self._repo.atualizar(meta)
        return meta

    async def cadastrar(
        self, usuario_id: uuid.UUID, request: MetaAposentadoriaRequest
    ) -> MetaAposentadoria:
        """Cadastra a meta; recusa se o usuário já tiver uma."""
        self._validar(request)
        if await self._repo.obter_por_usuario(usuario_id) is not None:
            raise ErroNegocio(
                "Já existe uma meta; só é permitida uma meta por usuário. "
                "Use a atualização para alterá-la."
            )
        meta = MetaAposentadoria(usuario_id=usuario_id)
        self._preencher(meta, request)
        return await self._repo.inserir(meta)

    async def obter(self, usuario_id: uuid.UUID) -> MetaAposentadoria:
        """Devolve a meta do próprio usuário ou levanta NaoEncontrado."""
        meta = await self._repo.obter_por_usuario(usuario_id)
        if meta is None:
            raise NaoEncontrado("Nenhuma meta de aposentadoria cadastrada.")
        return meta

    def _preencher(self, meta: MetaAposentadoria, request: MetaAposentadoriaRequest) -> None:
        meta.data_nascimento = request.data_nascimento
        meta.idade_desejada = request.idade_desejada
        meta.renda_mensal_desejada = request.renda_mensal_desejada

    def _validar(self, request: MetaAposentadoriaRequest) -> None:
        validar_meta(
            request.data_nascimento,
            request.idade_desejada,
            request.renda_mensal_desejada,
            self._hoje,
        )
