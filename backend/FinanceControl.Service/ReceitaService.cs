using FinanceControl.Model;
using FinanceControl.Repository;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public class ReceitaService : IReceitaService
{
    private readonly IReceitaRepository _repository;

    public ReceitaService(IReceitaRepository repository) => _repository = repository;

    private static DateTime ToUtc(DateTime value) =>
        value.Kind switch
        {
            DateTimeKind.Utc => value,
            DateTimeKind.Local => value.ToUniversalTime(),
            _ => DateTime.SpecifyKind(value, DateTimeKind.Utc),
        };

    private static DateTime? ToUtc(DateTime? value) =>
        value.HasValue ? ToUtc(value.Value) : null;

    public async Task<ReceitaResponse?> ObterPorIdAsync(Guid id, Guid usuarioId, CancellationToken ct = default)
    {
        var receita = await _repository.ObterPorIdAsync(id, ct);
        return receita is null || receita.UsuarioId != usuarioId ? null : MapToResponse(receita);
    }

    public async Task<IEnumerable<ReceitaResponse>> ListarPorUsuarioAsync(Guid usuarioId, DateTime? dataInicio = null, DateTime? dataFim = null, CancellationToken ct = default)
    {
        var inicioUtc = ToUtc(dataInicio);
        var fimUtc = ToUtc(dataFim);
        var receitas = await _repository.ListarPorUsuarioAsync(usuarioId, inicioUtc, fimUtc, ct);
        return receitas.Select(MapToResponse);
    }

    public async Task<ReceitaResponse> CriarAsync(Guid usuarioId, ReceitaCreateRequest request, CancellationToken ct = default)
    {
        var receita = new Receita
        {
            Id = Guid.NewGuid(),
            UsuarioId = usuarioId,
            Valor = request.Valor,
            Data = ToUtc(request.Data),
            Descricao = request.Descricao,
            CategoriaId = request.CategoriaId
        };
        await _repository.InserirAsync(receita, ct);
        return MapToResponse(receita);
    }

    public async Task<ReceitaResponse?> AtualizarAsync(Guid id, Guid usuarioId, ReceitaUpdateRequest request, CancellationToken ct = default)
    {
        var receita = await _repository.ObterPorIdAsync(id, ct);
        if (receita is null || receita.UsuarioId != usuarioId) return null;

        receita.Valor = request.Valor;
        receita.Data = ToUtc(request.Data);
        receita.Descricao = request.Descricao;
        receita.CategoriaId = request.CategoriaId;
        await _repository.AtualizarAsync(receita, ct);
        return MapToResponse(receita);
    }

    public async Task<bool> ExcluirAsync(Guid id, Guid usuarioId, CancellationToken ct = default)
    {
        var receita = await _repository.ObterPorIdAsync(id, ct);
        if (receita is null || receita.UsuarioId != usuarioId) return false;

        await _repository.ExcluirAsync(receita, ct);
        return true;
    }

    private static ReceitaResponse MapToResponse(Receita r) =>
        new(r.Id, r.UsuarioId, r.Valor, r.Data, r.Descricao, r.CategoriaId, r.Categoria?.Nome, r.DataCriacao);
}
