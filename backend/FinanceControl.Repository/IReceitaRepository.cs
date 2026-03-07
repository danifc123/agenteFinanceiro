using FinanceControl.Model;

namespace FinanceControl.Repository;

public interface IReceitaRepository
{
    Task<Receita?> ObterPorIdAsync(Guid id, CancellationToken ct = default);
    Task<IEnumerable<Receita>> ListarPorUsuarioAsync(Guid usuarioId, DateTime? dataInicio = null, DateTime? dataFim = null, CancellationToken ct = default);
    Task<Receita> InserirAsync(Receita receita, CancellationToken ct = default);
    Task AtualizarAsync(Receita receita, CancellationToken ct = default);
    Task ExcluirAsync(Receita receita, CancellationToken ct = default);
}
