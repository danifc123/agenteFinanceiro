"""Regras de negócio de usuários e autenticação."""

import uuid
from collections.abc import Sequence

from app.exceptions import ErroNegocio, NaoAutenticado, NaoEncontrado, Proibido
from app.ia.limite import LimitadorDeUso
from app.models import Usuario
from app.models.enums import TipoUsuario
from app.repositories.usuario import UsuarioRepository
from app.schemas.usuario import UsuarioCreateRequest, UsuarioUpdateRequest
from app.security import UsuarioAtual, hash_senha, senha_confere


class UsuarioService:
    def __init__(self, repo: UsuarioRepository, limitador_login: LimitadorDeUso) -> None:
        self._limitador_login = limitador_login
        self._repo = repo

    async def atualizar(
        self, id: uuid.UUID, request: UsuarioUpdateRequest, solicitante: UsuarioAtual
    ) -> Usuario:
        """Atualiza o nome. Permitido ao próprio usuário ou ao Root."""
        usuario = await self._obter_autorizado(id, solicitante)
        usuario.nome = request.nome
        await self._repo.atualizar(usuario)
        return usuario

    async def autenticar(self, email: str, senha: str) -> Usuario:
        """Valida as credenciais. Lança NaoAutenticado sem revelar se o e-mail existe.

        Toda tentativa conta no limite do e-mail (existindo conta ou não); passado o limite,
        lança LimiteExcedido sem checar a senha.
        """
        self._limitador_login.registrar(email.strip().lower())
        usuario = await self._repo.obter_por_email(email)
        if usuario is None or not senha_confere(senha, usuario.senha_hash):
            raise NaoAutenticado("Email ou senha inválidos.")
        return usuario

    async def criar(self, request: UsuarioCreateRequest) -> Usuario:
        """Registra um novo usuário (sempre Normal). Lança ErroNegocio se o e-mail já existir."""
        if await self._repo.obter_por_email(request.email) is not None:
            raise ErroNegocio(f"Já existe um usuário com o email {request.email}.")

        usuario = Usuario(
            id=uuid.uuid4(),
            nome=request.nome,
            email=request.email,
            senha_hash=hash_senha(request.senha),
            tipo_usuario=TipoUsuario.Normal,
        )
        return await self._repo.inserir(usuario)

    async def listar_todos(self) -> Sequence[Usuario]:
        """Lista todos os usuários (uso restrito ao Root, garantido no router)."""
        return await self._repo.listar_todos()

    async def obter(self, id: uuid.UUID, solicitante: UsuarioAtual) -> Usuario:
        """Retorna o usuário. Permitido ao próprio usuário ou ao Root."""
        return await self._obter_autorizado(id, solicitante)

    async def obter_por_email(self, email: str) -> Usuario | None:
        """Busca por e-mail, sem checagem de acesso (uso interno, ex.: recuperação de senha)."""
        return await self._repo.obter_por_email(email)

    async def _obter_autorizado(self, id: uuid.UUID, solicitante: UsuarioAtual) -> Usuario:
        if not solicitante.is_root and solicitante.id != id:
            raise Proibido("Acesso negado.")
        usuario = await self._repo.obter_por_id(id)
        if usuario is None:
            raise NaoEncontrado("Usuário não encontrado.")
        return usuario
