using FinanceControl.Model;

namespace FinanceControl.Repository;

public interface IUsuarioRepository
{
    Task<Usuario?> ObterPorIdAsync(Guid id, CancellationToken ct = default);
    Task<Usuario?> ObterPorEmailAsync(string email, CancellationToken ct = default);
    Task<IEnumerable<Usuario>> ListarTodosAsync(CancellationToken ct = default);
    Task<Usuario> InserirAsync(Usuario usuario, CancellationToken ct = default);
    Task AtualizarAsync(Usuario usuario, CancellationToken ct = default);
}
