using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public interface IReceitaService
{
    Task<ReceitaResponse?> ObterPorIdAsync(Guid id, Guid usuarioId, CancellationToken ct = default);
    Task<IEnumerable<ReceitaResponse>> ListarPorUsuarioAsync(Guid usuarioId, DateTime? dataInicio = null, DateTime? dataFim = null, CancellationToken ct = default);
    Task<ReceitaResponse> CriarAsync(Guid usuarioId, ReceitaCreateRequest request, CancellationToken ct = default);
    Task<ReceitaResponse?> AtualizarAsync(Guid id, Guid usuarioId, ReceitaUpdateRequest request, CancellationToken ct = default);
    Task<bool> ExcluirAsync(Guid id, Guid usuarioId, CancellationToken ct = default);
}
