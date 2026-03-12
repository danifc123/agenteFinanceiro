using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public interface IPlanoInvestimentoService
{
    Task<IEnumerable<PlanoInvestimentoListItem>> ListarPorUsuarioAsync(
        Guid usuarioId,
        CancellationToken ct = default);

    Task<PlanoInvestimentoDetail?> ObterPorIdAsync(
        Guid id,
        Guid usuarioId,
        CancellationToken ct = default);

    Task<PlanoInvestimentoDetail> CriarAsync(
        Guid usuarioId,
        PlanoInvestimentoCreateRequest request,
        CancellationToken ct = default);
}

