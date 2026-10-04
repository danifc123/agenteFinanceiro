"""Regras de negócio de categorias."""

import uuid
from collections.abc import Sequence

from app.exceptions import ErroNegocio, NaoEncontrado, Proibido
from app.models import Categoria
from app.models.enums import TipoCategoria
from app.repositories.categoria import CategoriaRepository
from app.schemas.categoria import CategoriaCreateRequest, CategoriaUpdateRequest
from app.security import UsuarioAtual


class CategoriaService:
    def __init__(self, repo: CategoriaRepository) -> None:
        self._repo = repo

    async def atualizar(
        self, id: uuid.UUID, request: CategoriaUpdateRequest, solicitante: UsuarioAtual
    ) -> Categoria:
        """Renomeia a categoria. Categorias do sistema só podem ser alteradas pelo Root."""
        categoria = await self._buscar(id)
        if categoria.usuario_id is None:
            if not solicitante.is_root:
                raise Proibido("Apenas o administrador pode alterar categorias do sistema.")
        else:
            self._exigir_dono(categoria, solicitante)

        categoria.nome = request.nome
        await self._repo.atualizar(categoria)
        return categoria

    async def criar(self, usuario_id: uuid.UUID, request: CategoriaCreateRequest) -> Categoria:
        """Cria uma categoria personalizada do usuário."""
        categoria = Categoria(
            id=uuid.uuid4(), nome=request.nome, tipo=request.tipo, usuario_id=usuario_id
        )
        return await self._repo.inserir(categoria)

    async def excluir(self, id: uuid.UUID, solicitante: UsuarioAtual) -> None:
        """Exclui uma categoria do usuário. Categorias do sistema nunca podem ser excluídas."""
        categoria = await self._buscar(id)
        if categoria.usuario_id is None:
            raise ErroNegocio("Não é possível excluir categoria do sistema.")
        self._exigir_dono(categoria, solicitante)
        await self._repo.excluir(categoria)

    async def listar_minhas(
        self, usuario_id: uuid.UUID, tipo: TipoCategoria | None = None
    ) -> Sequence[Categoria]:
        """Lista as categorias personalizadas do usuário."""
        return await self._repo.listar_por_usuario(usuario_id, tipo)

    async def listar_sistema(self, tipo: TipoCategoria | None = None) -> Sequence[Categoria]:
        """Lista as categorias padrão do sistema."""
        return await self._repo.listar_sistema(tipo)

    async def obter(self, id: uuid.UUID, solicitante: UsuarioAtual) -> Categoria:
        """Retorna uma categoria do sistema ou do próprio usuário (Root acessa qualquer uma)."""
        categoria = await self._buscar(id)
        if categoria.usuario_id is not None:
            self._exigir_dono(categoria, solicitante)
        return categoria

    async def _buscar(self, id: uuid.UUID) -> Categoria:
        categoria = await self._repo.obter_por_id(id)
        if categoria is None:
            raise NaoEncontrado("Categoria não encontrada.")
        return categoria

    @staticmethod
    def _exigir_dono(categoria: Categoria, solicitante: UsuarioAtual) -> None:
        if categoria.usuario_id != solicitante.id and not solicitante.is_root:
            raise Proibido("Acesso negado.")
