"""Models de investimento: carteiras modelo (catálogo) e planos salvos pelos usuários."""

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, DataHoraColumn, IntEnumColumn, agora_utc
from app.models.enums import ClasseAtivo, ObjetivoInvestimento, PerfilRisco


class CarteiraModelo(Base):
    """Modelo de carteira para um perfil, objetivo e horizonte de prazo."""

    __tablename__ = "CarteirasModelo"

    classes: Mapped[list["CarteiraModeloClasse"]] = relationship(lazy="selectin")
    descricao: Mapped[str] = mapped_column("Descricao", String(1000))
    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column("Nome", String(200))
    objetivo: Mapped[ObjetivoInvestimento] = mapped_column(
        "Objetivo", IntEnumColumn(ObjetivoInvestimento)
    )
    perfil_risco: Mapped[PerfilRisco] = mapped_column("PerfilRisco", IntEnumColumn(PerfilRisco))
    prazo_max_anos: Mapped[int | None] = mapped_column("PrazoMaxAnos", Integer)
    prazo_min_anos: Mapped[int] = mapped_column("PrazoMinAnos", Integer)


class CarteiraModeloClasse(Base):
    """Percentual (0-100) de uma classe de ativo dentro de uma carteira modelo."""

    __tablename__ = "CarteirasModeloClasses"

    carteira_modelo_id: Mapped[uuid.UUID] = mapped_column(
        "CarteiraModeloId", Uuid, ForeignKey("CarteirasModelo.Id", ondelete="CASCADE"), index=True
    )
    classe_ativo: Mapped[ClasseAtivo] = mapped_column("ClasseAtivo", IntEnumColumn(ClasseAtivo))
    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    percentual: Mapped[Decimal] = mapped_column("Percentual", Numeric(5, 2))


class PlanoInvestimento(Base):
    """Plano de investimento salvo pelo usuário a partir de uma projeção."""

    __tablename__ = "PlanosInvestimento"

    aporte_mensal: Mapped[Decimal] = mapped_column("AporteMensal", Numeric(18, 2))
    criado_em: Mapped[datetime] = mapped_column("CriadoEm", DataHoraColumn, default=agora_utc)
    id: Mapped[uuid.UUID] = mapped_column("Id", Uuid, primary_key=True, default=uuid.uuid4)
    nome: Mapped[str] = mapped_column("Nome", String(200))
    objetivo: Mapped[ObjetivoInvestimento] = mapped_column(
        "Objetivo", IntEnumColumn(ObjetivoInvestimento)
    )
    perfil_risco: Mapped[PerfilRisco] = mapped_column("PerfilRisco", IntEnumColumn(PerfilRisco))
    prazo_anos: Mapped[int] = mapped_column("PrazoAnos", Integer)
    # Taxa anual em porcentagem (ex.: 8 = 8% a.a.).
    taxa_anual: Mapped[Decimal] = mapped_column("TaxaAnual", Numeric(5, 2))
    usuario_id: Mapped[uuid.UUID] = mapped_column("UsuarioId", Uuid, index=True)
    valor_inicial: Mapped[Decimal] = mapped_column("ValorInicial", Numeric(18, 2))
