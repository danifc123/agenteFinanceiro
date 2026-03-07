using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public interface IUsuarioService
{
    Task<UsuarioResponse?> ObterPorIdAsync(Guid id, CancellationToken ct = default);
    Task<UsuarioResponse?> ObterPorEmailAsync(string email, CancellationToken ct = default);
    Task<UsuarioResponse> CriarAsync(UsuarioCreateRequest request, CancellationToken ct = default);
    Task<UsuarioResponse?> AtualizarAsync(Guid id, UsuarioUpdateRequest request, CancellationToken ct = default);
}
