using FinanceControl.Model;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public interface ICategoriaService
{
    Task<CategoriaResponse?> ObterPorIdAsync(Guid id, CancellationToken ct = default);
    Task<IEnumerable<CategoriaResponse>> ListarPorUsuarioAsync(Guid usuarioId, TipoCategoria? tipo = null, CancellationToken ct = default);
    Task<IEnumerable<CategoriaResponse>> ListarSistemaAsync(TipoCategoria? tipo = null, CancellationToken ct = default);
    Task<CategoriaResponse> CriarAsync(CategoriaCreateRequest request, CancellationToken ct = default);
    Task<CategoriaResponse?> AtualizarAsync(Guid id, CategoriaUpdateRequest request, CancellationToken ct = default);
    Task<bool> ExcluirAsync(Guid id, CancellationToken ct = default);
}
