"""Exclusão da própria conta (spec account-deletion)."""

import uuid

from app.exceptions import ErroNegocio, NaoEncontrado, Proibido
from app.ia.limite import LimitadorDeUso
from app.models.enums import TipoUsuario
from app.repositories.conta import ContaRepository
from app.repositories.usuario import UsuarioRepository
from app.security import UsuarioAtual, senha_confere


class ExclusaoContaService:
    def __init__(
        self, usuarios: UsuarioRepository, conta: ContaRepository, limitador: LimitadorDeUso
    ) -> None:
        self._conta = conta
        self._limitador = limitador
        self._usuarios = usuarios

    async def excluir(self, alvo_id: uuid.UUID, solicitante: UsuarioAtual, senha: str) -> None:
        """Exclui a conta do próprio solicitante, se a senha atual conferir.

        Levanta Proibido (conta de outro, inclusive para o Root; ou conta Root), LimiteExcedido
        (5 tentativas por minuto: a rota confirma senha e não pode virar oráculo de senha para
        quem roubou um token) e ErroNegocio (senha não confere; 400 e não 401, para o app não
        confundir com sessão expirada). Nada é apagado em nenhuma recusa.
        """
        if solicitante.id != alvo_id:
            raise Proibido("Você só pode excluir a própria conta.")
        usuario = await self._usuarios.obter_por_id(alvo_id)
        if usuario is None:
            raise NaoEncontrado("Usuário não encontrado.")
        if usuario.tipo_usuario is TipoUsuario.Root or solicitante.is_root:
            raise Proibido(
                "A conta Root não pode ser excluída: o sistema ficaria sem administrador."
            )
        self._limitador.registrar(solicitante.id)
        if not senha_confere(senha, usuario.senha_hash):
            raise ErroNegocio("A senha não confere.")
        await self._conta.apagar_tudo(alvo_id)
