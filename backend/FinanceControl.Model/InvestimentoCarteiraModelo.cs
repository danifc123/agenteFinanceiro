namespace FinanceControl.Model;

/// <summary>
/// Perfil de risco do investidor para fins de sugestão de carteira.
/// </summary>
public enum PerfilRisco
{
    Conservador = 0,
    Moderado = 1,
    Agressivo = 2
}

/// <summary>
/// Objetivo principal do investimento.
/// </summary>
public enum ObjetivoInvestimento
{
    ReservaEmergencia = 0,
    MedioPrazo = 1,
    AposentadoriaLongoPrazo = 2
}

/// <summary>
/// Classes de ativos usadas na composição das carteiras modelo.
/// </summary>
public enum ClasseAtivo
{
    Caixa = 0,
    PosFixadoCDI = 1,
    PosFixadoSelic = 2,
    IPCA = 3,
    PreFixado = 4,
    AcoesBrasil = 5,
    AcoesExterior = 6,
    FundosImobiliarios = 7
}

/// <summary>
/// Define um modelo de carteira de investimentos para um determinado perfil, objetivo e horizonte de prazo.
/// </summary>
public class CarteiraModelo
{
    public Guid Id { get; set; }
    public string Nome { get; set; } = string.Empty;
    public string Descricao { get; set; } = string.Empty;

    public PerfilRisco PerfilRisco { get; set; }
    public ObjetivoInvestimento Objetivo { get; set; }

    /// <summary>
    /// Prazo mínimo recomendado, em anos.
    /// </summary>
    public int PrazoMinAnos { get; set; }

    /// <summary>
    /// Prazo máximo recomendado, em anos. Pode ser null quando for “sem limite superior”.
    /// </summary>
    public int? PrazoMaxAnos { get; set; }

    public ICollection<CarteiraModeloClasse> Classes { get; set; } = [];
}

/// <summary>
/// Composição de uma carteira modelo em termos de classes de ativos e percentuais.
/// </summary>
public class CarteiraModeloClasse
{
    public Guid Id { get; set; }

    public Guid CarteiraModeloId { get; set; }
    public CarteiraModelo? CarteiraModelo { get; set; }

    public ClasseAtivo ClasseAtivo { get; set; }

    /// <summary>
    /// Percentual da carteira destinado a esta classe de ativo (0-100).
    /// </summary>
    public decimal Percentual { get; set; }
}

