"""Enums do domínio. Os valores inteiros são persistidos e expostos na API (contrato do front)."""

from enum import IntEnum


class ClasseAtivo(IntEnum):
    """Classes de ativos usadas na composição das carteiras modelo."""

    AcoesBrasil = 5
    AcoesExterior = 6
    Caixa = 0
    FundosImobiliarios = 7
    IPCA = 3
    PosFixadoCDI = 1
    PosFixadoSelic = 2
    PreFixado = 4


class ObjetivoInvestimento(IntEnum):
    """Objetivo principal do investimento."""

    AposentadoriaLongoPrazo = 2
    MedioPrazo = 1
    ReservaEmergencia = 0


class PapelChat(IntEnum):
    """Quem escreveu a mensagem do chat."""

    Assistente = 1
    Usuario = 0


class PerfilRisco(IntEnum):
    """Perfil de risco do investidor para fins de sugestão de carteira."""

    Agressivo = 2
    Conservador = 0
    Moderado = 1


class TipoCategoria(IntEnum):
    """Natureza da categoria: classifica receitas ou despesas."""

    Despesa = 1
    Receita = 0


class TipoLancamento(IntEnum):
    """Natureza do lançamento (receita ou despesa) quanto à recorrência."""

    Fixo = 0
    Variavel = 1


class TipoUsuario(IntEnum):
    """Normal (cliente) ou Root (administrador, sem acesso aos dados financeiros dos clientes)."""

    Normal = 0
    Root = 1


class TipoProvedorIA(IntEnum):
    """Provedor de IA escolhido pelo usuário. Generico fala o formato OpenAI em endereço próprio."""

    Anthropic = 0
    Generico = 3
    Google = 1
    OpenAI = 2
