namespace FinanceControl.Model;

/// <summary>
/// Representa um usuário do sistema de controle financeiro.
/// </summary>
public class Usuario
{
    public Guid Id { get; set; }
    public string Nome { get; set; } = string.Empty;
    public string Email { get; set; } = string.Empty;
    public string SenhaHash { get; set; } = string.Empty;
    public TipoUsuario TipoUsuario { get; set; } = TipoUsuario.Normal;
    public DateTime DataCriacao { get; set; } = DateTime.UtcNow;

    public ICollection<Receita> Receitas { get; set; } = [];
    public ICollection<Despesa> Despesas { get; set; } = [];
    public ICollection<Categoria> Categorias { get; set; } = [];
}
