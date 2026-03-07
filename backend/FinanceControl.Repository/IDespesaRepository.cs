using FinanceControl.Model;

namespace FinanceControl.Repository;

public interface IDespesaRepository
{
    Task<Despesa?> ObterPorIdAsync(Guid id, CancellationToken ct = default);
    Task<IEnumerable<Despesa>> ListarPorUsuarioAsync(Guid usuarioId, DateTime? dataInicio = null, DateTime? dataFim = null, CancellationToken ct = default);
    Task<Despesa> InserirAsync(Despesa despesa, CancellationToken ct = default);
    Task AtualizarAsync(Despesa despesa, CancellationToken ct = default);
    Task ExcluirAsync(Despesa despesa, CancellationToken ct = default);
}
