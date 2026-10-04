"""Dados padrão do sistema: categorias, carteiras modelo e usuário Root.

Os ids são fixos para que o seed seja idempotente e compatível com bancos já existentes.
"""

import uuid
from decimal import Decimal

from app.models import CarteiraModelo, CarteiraModeloClasse, Categoria, Usuario
from app.models.enums import (
    ClasseAtivo,
    ObjetivoInvestimento,
    PerfilRisco,
    TipoCategoria,
    TipoUsuario,
)
from app.security import hash_senha

EMAIL_ROOT = "root@financecontrol.local"
ID_ROOT = uuid.UUID("00000000-0000-0000-0000-000000000001")

_CARTEIRA_CONSERVADORA = uuid.UUID("22222222-2222-2222-2222-222222222201")
_CARTEIRA_LONGO_PRAZO = uuid.UUID("22222222-2222-2222-2222-222222222203")
_CARTEIRA_MEDIO_PRAZO = uuid.UUID("22222222-2222-2222-2222-222222222202")


def categorias_padrao() -> list[Categoria]:
    """Categorias do sistema (usuario_id nulo), disponíveis a todos os usuários."""
    dados = [
        ("11111111-1111-1111-1111-111111111101", "Alimentação", TipoCategoria.Despesa),
        ("11111111-1111-1111-1111-111111111102", "Transporte", TipoCategoria.Despesa),
        ("11111111-1111-1111-1111-111111111103", "Lazer", TipoCategoria.Despesa),
        ("11111111-1111-1111-1111-111111111104", "Saúde", TipoCategoria.Despesa),
        ("11111111-1111-1111-1111-111111111105", "Moradia", TipoCategoria.Despesa),
        ("11111111-1111-1111-1111-111111111106", "Educação", TipoCategoria.Despesa),
        ("11111111-1111-1111-1111-111111111107", "Salário", TipoCategoria.Receita),
        ("11111111-1111-1111-1111-111111111108", "Freelance", TipoCategoria.Receita),
        ("11111111-1111-1111-1111-111111111109", "Investimentos", TipoCategoria.Receita),
    ]
    return [
        Categoria(id=uuid.UUID(id_), nome=nome, tipo=tipo, usuario_id=None)
        for id_, nome, tipo in dados
    ]


def carteiras_modelo() -> list[CarteiraModelo]:
    """Carteiras modelo usadas nas recomendações de investimento."""
    return [
        CarteiraModelo(
            id=_CARTEIRA_CONSERVADORA,
            nome="Reserva de emergência conservadora",
            descricao="Carteira focada em liquidez e segurança para reserva de emergência "
            "em até 2 anos.",
            perfil_risco=PerfilRisco.Conservador,
            objetivo=ObjetivoInvestimento.ReservaEmergencia,
            prazo_min_anos=0,
            prazo_max_anos=2,
        ),
        CarteiraModelo(
            id=_CARTEIRA_MEDIO_PRAZO,
            nome="Objetivo de médio prazo moderado",
            descricao="Carteira equilibrada para objetivos em 3 a 7 anos, "
            "combinando renda fixa e um pouco de renda variável.",
            perfil_risco=PerfilRisco.Moderado,
            objetivo=ObjetivoInvestimento.MedioPrazo,
            prazo_min_anos=3,
            prazo_max_anos=7,
        ),
        CarteiraModelo(
            id=_CARTEIRA_LONGO_PRAZO,
            nome="Aposentadoria de longo prazo agressiva",
            descricao="Carteira voltada para crescimento de patrimônio no longo prazo (8+ anos), "
            "com maior exposição à renda variável.",
            perfil_risco=PerfilRisco.Agressivo,
            objetivo=ObjetivoInvestimento.AposentadoriaLongoPrazo,
            prazo_min_anos=8,
            prazo_max_anos=None,
        ),
    ]


def classes_das_carteiras() -> list[CarteiraModeloClasse]:
    """Composição (classe de ativo e percentual) de cada carteira modelo."""
    dados = [
        (1, _CARTEIRA_CONSERVADORA, ClasseAtivo.PosFixadoSelic, 70),
        (2, _CARTEIRA_CONSERVADORA, ClasseAtivo.PosFixadoCDI, 20),
        (3, _CARTEIRA_CONSERVADORA, ClasseAtivo.Caixa, 10),
        (4, _CARTEIRA_MEDIO_PRAZO, ClasseAtivo.PosFixadoCDI, 40),
        (5, _CARTEIRA_MEDIO_PRAZO, ClasseAtivo.IPCA, 30),
        (6, _CARTEIRA_MEDIO_PRAZO, ClasseAtivo.PreFixado, 10),
        (7, _CARTEIRA_MEDIO_PRAZO, ClasseAtivo.AcoesBrasil, 15),
        (8, _CARTEIRA_MEDIO_PRAZO, ClasseAtivo.FundosImobiliarios, 5),
        (9, _CARTEIRA_LONGO_PRAZO, ClasseAtivo.AcoesBrasil, 40),
        (10, _CARTEIRA_LONGO_PRAZO, ClasseAtivo.AcoesExterior, 25),
        (11, _CARTEIRA_LONGO_PRAZO, ClasseAtivo.FundosImobiliarios, 15),
        (12, _CARTEIRA_LONGO_PRAZO, ClasseAtivo.IPCA, 15),
        (13, _CARTEIRA_LONGO_PRAZO, ClasseAtivo.PosFixadoCDI, 5),
    ]
    return [
        CarteiraModeloClasse(
            id=uuid.UUID(f"33333333-3333-3333-3333-3333333333{numero:02d}"),
            carteira_modelo_id=carteira_id,
            classe_ativo=classe,
            percentual=Decimal(percentual),
        )
        for numero, carteira_id, classe, percentual in dados
    ]


def usuario_root(senha: str) -> Usuario:
    """Administrador do sistema, sem acesso aos dados financeiros dos clientes."""
    return Usuario(
        id=ID_ROOT,
        nome="Root",
        email=EMAIL_ROOT,
        senha_hash=hash_senha(senha),
        tipo_usuario=TipoUsuario.Root,
    )
