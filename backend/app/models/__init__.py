"""Importar os models aqui garante o registro de todas as tabelas no metadata."""

from app.models.base import Base
from app.models.categoria import Categoria
from app.models.investimento import CarteiraModelo, CarteiraModeloClasse, PlanoInvestimento
from app.models.lancamento import Despesa, Receita
from app.models.usuario import Usuario

__all__ = [
    "Base",
    "CarteiraModelo",
    "CarteiraModeloClasse",
    "Categoria",
    "Despesa",
    "PlanoInvestimento",
    "Receita",
    "Usuario",
]
