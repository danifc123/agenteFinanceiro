namespace FinanceControl.Model;

/// <summary>
/// Representa uma receita (entrada de dinheiro) do usuário.
/// </summary>
public class Receita
{
    public Guid Id { get; set; }
    public Guid UsuarioId { get; set; }
    public decimal Valor { get; set; }
    public DateTime Data { get; set; }
    public string Descricao { get; set; } = string.Empty;
    public Guid? CategoriaId { get; set; }
    public Categoria? Categoria { get; set; }
    public DateTime DataCriacao { get; set; } = DateTime.UtcNow;

    public Usuario Usuario { get; set; } = null!;
}
