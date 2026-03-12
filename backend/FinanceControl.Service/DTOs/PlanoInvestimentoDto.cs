using FinanceControl.Model;

namespace FinanceControl.Service.DTOs;

public record PlanoInvestimentoListItem(
    Guid Id,
    string Nome,
    decimal ValorInicial,
    decimal AporteMensal,
    decimal TaxaAnual,
    int PrazoAnos,
    DateTime CriadoEm,
    PerfilRisco PerfilRisco,
    ObjetivoInvestimento Objetivo);

public record PlanoInvestimentoDetail(
    Guid Id,
    string Nome,
    decimal ValorInicial,
    decimal AporteMensal,
    decimal TaxaAnual,
    int PrazoAnos,
    DateTime CriadoEm,
    PerfilRisco PerfilRisco,
    ObjetivoInvestimento Objetivo);

public record PlanoInvestimentoCreateRequest(
    string Nome,
    decimal ValorInicial,
    decimal AporteMensal,
    decimal TaxaAnual,
    int PrazoAnos,
    PerfilRisco PerfilRisco,
    ObjetivoInvestimento Objetivo);

