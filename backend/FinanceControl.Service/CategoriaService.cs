using FinanceControl.Model;
using FinanceControl.Repository;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public class CategoriaService : ICategoriaService
{
    private readonly ICategoriaRepository _repository;

    public CategoriaService(ICategoriaRepository repository) => _repository = repository;

    public async Task<CategoriaResponse?> ObterPorIdAsync(Guid id, CancellationToken ct = default)
    {
        var cat = await _repository.ObterPorIdAsync(id, ct);
        return cat is null ? null : MapToResponse(cat);
    }

    public async Task<IEnumerable<CategoriaResponse>> ListarPorUsuarioAsync(Guid usuarioId, TipoCategoria? tipo = null, CancellationToken ct = default)
    {
        var categorias = await _repository.ListarPorUsuarioAsync(usuarioId, tipo, ct);
        return categorias.Select(MapToResponse);
    }

    public async Task<IEnumerable<CategoriaResponse>> ListarSistemaAsync(TipoCategoria? tipo = null, CancellationToken ct = default)
    {
        var categorias = await _repository.ListarSistemaAsync(tipo, ct);
        return categorias.Select(MapToResponse);
    }

    public async Task<CategoriaResponse> CriarAsync(CategoriaCreateRequest request, CancellationToken ct = default)
    {
        var categoria = new Categoria
        {
            Id = Guid.NewGuid(),
            Nome = request.Nome,
            Tipo = request.Tipo,
            UsuarioId = request.UsuarioId
        };
        await _repository.InserirAsync(categoria, ct);
        return MapToResponse(categoria);
    }

    public async Task<CategoriaResponse?> AtualizarAsync(Guid id, CategoriaUpdateRequest request, CancellationToken ct = default)
    {
        var categoria = await _repository.ObterPorIdAsync(id, ct);
        if (categoria is null) return null;

        categoria.Nome = request.Nome;
        await _repository.AtualizarAsync(categoria, ct);
        return MapToResponse(categoria);
    }

    public async Task<bool> ExcluirAsync(Guid id, CancellationToken ct = default)
    {
        var categoria = await _repository.ObterPorIdAsync(id, ct);
        if (categoria is null) return false;

        await _repository.ExcluirAsync(categoria, ct);
        return true;
    }

    private static CategoriaResponse MapToResponse(Categoria c) =>
        new(c.Id, c.Nome, c.Tipo, c.UsuarioId);
}
