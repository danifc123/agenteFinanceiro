using System;

namespace FinanceControl.Model;

/// <summary>
/// Representa um plano de investimento salvo pelo usuário, originado de uma projeção.
/// </summary>
public class PlanoInvestimento
{
    public Guid Id { get; set; }

    public Guid UsuarioId { get; set; }

    public string Nome { get; set; } = string.Empty;

    public decimal ValorInicial { get; set; }

    public decimal AporteMensal { get; set; }

    /// <summary>
    /// Taxa anual utilizada na projeção, em porcentagem (ex.: 8 = 8% a.a).
    /// </summary>
    public decimal TaxaAnual { get; set; }

    public int PrazoAnos { get; set; }

    public PerfilRisco PerfilRisco { get; set; }

    public ObjetivoInvestimento Objetivo { get; set; }

    public DateTime CriadoEm { get; set; } = DateTime.UtcNow;
}

