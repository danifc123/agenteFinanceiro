using FinanceControl.Model;

namespace FinanceControl.Service.DTOs;

public record CarteiraClasseResponse(
    ClasseAtivo ClasseAtivo,
    decimal Percentual,
    string DescricaoClasse);

public record RecomendacaoInvestimentoResponse(
    string CarteiraNome,
    string CarteiraDescricao,
    PerfilRisco PerfilRisco,
    ObjetivoInvestimento Objetivo,
    int PrazoSugeridoMinAnos,
    int? PrazoSugeridoMaxAnos,
    IReadOnlyCollection<CarteiraClasseResponse> Alocacoes,
    string ResumoTexto);

public record RecomendacaoInvestimentoRequest(
    PerfilRisco PerfilRisco,
    ObjetivoInvestimento Objetivo,
    int PrazoAnos,
    decimal ValorInicial,
    decimal AporteMensal);

