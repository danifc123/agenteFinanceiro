using FinanceControl.Model;

namespace FinanceControl.Repository;

public interface ICategoriaRepository
{
    Task<Categoria?> ObterPorIdAsync(Guid id, CancellationToken ct = default);
    Task<IEnumerable<Categoria>> ListarPorUsuarioAsync(Guid usuarioId, TipoCategoria? tipo = null, CancellationToken ct = default);
    Task<IEnumerable<Categoria>> ListarSistemaAsync(TipoCategoria? tipo = null, CancellationToken ct = default);
    Task<Categoria> InserirAsync(Categoria categoria, CancellationToken ct = default);
    Task AtualizarAsync(Categoria categoria, CancellationToken ct = default);
    Task ExcluirAsync(Categoria categoria, CancellationToken ct = default);
}
