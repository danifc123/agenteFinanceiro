using FinanceControl.Model;
using FinanceControl.Repository;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public class UsuarioService : IUsuarioService
{
    private readonly IUsuarioRepository _repository;

    public UsuarioService(IUsuarioRepository repository) => _repository = repository;

    public async Task<UsuarioResponse?> ObterPorIdAsync(Guid id, CancellationToken ct = default)
    {
        var usuario = await _repository.ObterPorIdAsync(id, ct);
        return usuario is null ? null : MapToResponse(usuario);
    }

    public async Task<UsuarioResponse?> ObterPorEmailAsync(string email, CancellationToken ct = default)
    {
        var usuario = await _repository.ObterPorEmailAsync(email, ct);
        return usuario is null ? null : MapToResponse(usuario);
    }

    public async Task<UsuarioResponse> CriarAsync(UsuarioCreateRequest request, CancellationToken ct = default)
    {
        var existente = await _repository.ObterPorEmailAsync(request.Email, ct);
        if (existente is not null)
            throw new InvalidOperationException($"Já existe um usuário com o email {request.Email}.");

        var usuario = new Usuario
        {
            Id = Guid.NewGuid(),
            Nome = request.Nome,
            Email = request.Email,
            SenhaHash = BCrypt.Net.BCrypt.HashPassword(request.Senha),
            TipoUsuario = TipoUsuario.Normal
        };
        await _repository.InserirAsync(usuario, ct);
        return MapToResponse(usuario);
    }

    public async Task<UsuarioResponse?> AtualizarAsync(Guid id, UsuarioUpdateRequest request, CancellationToken ct = default)
    {
        var usuario = await _repository.ObterPorIdAsync(id, ct);
        if (usuario is null) return null;

        usuario.Nome = request.Nome;
        await _repository.AtualizarAsync(usuario, ct);
        return MapToResponse(usuario);
    }

    public async Task<IEnumerable<UsuarioResponse>> ListarTodosAsync(CancellationToken ct = default)
    {
        var usuarios = await _repository.ListarTodosAsync(ct);
        return usuarios.Select(MapToResponse);
    }

    public async Task<UsuarioResponse?> LoginAsync(string email, string senha, CancellationToken ct = default)
    {
        var usuario = await _repository.ObterPorEmailAsync(email, ct);
        if (usuario is null || !BCrypt.Net.BCrypt.Verify(senha, usuario.SenhaHash))
            return null;
        return MapToResponse(usuario);
    }

    private static UsuarioResponse MapToResponse(Usuario u) =>
        new(u.Id, u.Nome, u.Email, u.TipoUsuario, u.DataCriacao);
}
