"""Exclusão de uma conta e de todos os dados dela, numa única transação."""

import uuid

from sqlalchemy import Delete, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Categoria,
    ConfiguracaoIA,
    Despesa,
    MensagemChat,
    MetaAposentadoria,
    PlanoInvestimento,
    Receita,
    Usuario,
)


class ContaRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def apagar_tudo(self, usuario_id: uuid.UUID) -> None:
        """Apaga os dados do usuário e, por último, o usuário. Tudo ou nada.

        Explícito (não depende da cascata do banco): `PlanosInvestimento` não tem FK para
        `Usuarios` e a cascata não roda no SQLite dos testes. Se qualquer passo falhar, nada é
        apagado.
        """
        try:
            for remocao in self._remocoes(usuario_id):
                await self._session.execute(remocao)
            await self._session.commit()
        except Exception:
            await self._session.rollback()
            raise

    def _remocoes(self, usuario_id: uuid.UUID) -> list[Delete]:
        """Os DELETEs, na ordem: lançamentos antes das categorias que eles referenciam.

        Ao criar uma tabela com `UsuarioId`, inclua-a aqui (o teste de exclusão avisa se faltar).
        Categorias do sistema (sem dono) não são tocadas.
        """
        por_dono = [
            MensagemChat,
            MetaAposentadoria,
            ConfiguracaoIA,
            PlanoInvestimento,
            Despesa,
            Receita,
            Categoria,
        ]
        remocoes = [delete(modelo).where(modelo.usuario_id == usuario_id) for modelo in por_dono]
        return [*remocoes, delete(Usuario).where(Usuario.id == usuario_id)]
