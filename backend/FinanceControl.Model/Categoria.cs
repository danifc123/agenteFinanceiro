namespace FinanceControl.Model;

/// <summary>
/// Representa uma categoria para classificação de receitas e despesas.
/// Categorias podem ser do sistema (UsuarioId null) ou personalizadas por usuário.
/// </summary>
public class Categoria
{
    public Guid Id { get; set; }
    public string Nome { get; set; } = string.Empty;
    public TipoCategoria Tipo { get; set; }
    public Guid? UsuarioId { get; set; }
    public Usuario? Usuario { get; set; }

    public ICollection<Receita> Receitas { get; set; } = [];
    public ICollection<Despesa> Despesas { get; set; } = [];
}

public enum TipoCategoria
{
    Receita = 0,
    Despesa = 1
}
