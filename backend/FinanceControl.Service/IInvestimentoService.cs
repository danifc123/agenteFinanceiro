using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public interface IInvestimentoService
{
    Task<RecomendacaoInvestimentoResponse?> GerarRecomendacaoAsync(
        Guid usuarioId,
        RecomendacaoInvestimentoRequest request,
        CancellationToken ct = default);
}

