using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public interface IDespesaService
{
    Task<DespesaResponse?> ObterPorIdAsync(Guid id, Guid usuarioId, CancellationToken ct = default);
    Task<IEnumerable<DespesaResponse>> ListarPorUsuarioAsync(Guid usuarioId, DateTime? dataInicio = null, DateTime? dataFim = null, CancellationToken ct = default);
    Task<DespesaResponse> CriarAsync(Guid usuarioId, DespesaCreateRequest request, CancellationToken ct = default);
    Task<DespesaResponse?> AtualizarAsync(Guid id, Guid usuarioId, DespesaUpdateRequest request, CancellationToken ct = default);
    Task<bool> ExcluirAsync(Guid id, Guid usuarioId, CancellationToken ct = default);
}
