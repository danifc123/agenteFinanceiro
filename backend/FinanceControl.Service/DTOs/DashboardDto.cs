namespace FinanceControl.Service.DTOs;

/// <summary>
/// Resumo financeiro de um mês (receitas, despesas e valor economizado).
/// </summary>
public record ResumoMensalDto(int Ano, int Mes, decimal TotalReceitas, decimal TotalDespesas, decimal Economizado);
