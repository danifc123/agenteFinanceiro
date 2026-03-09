using FinanceControl.Model;
using FinanceControl.Repository;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Service;

public class DespesaService : IDespesaService
{
    private readonly IDespesaRepository _repository;

    public DespesaService(IDespesaRepository repository) => _repository = repository;

    private static DateTime ToUtc(DateTime value) =>
        value.Kind switch
        {
            DateTimeKind.Utc => value,
            DateTimeKind.Local => value.ToUniversalTime(),
            _ => DateTime.SpecifyKind(value, DateTimeKind.Utc),
        };

    private static DateTime? ToUtc(DateTime? value) =>
        value.HasValue ? ToUtc(value.Value) : null;

    public async Task<DespesaResponse?> ObterPorIdAsync(Guid id, Guid usuarioId, CancellationToken ct = default)
    {
        var despesa = await _repository.ObterPorIdAsync(id, ct);
        return despesa is null || despesa.UsuarioId != usuarioId ? null : MapToResponse(despesa);
    }

    public async Task<IEnumerable<DespesaResponse>> ListarPorUsuarioAsync(Guid usuarioId, DateTime? dataInicio = null, DateTime? dataFim = null, CancellationToken ct = default)
    {
        var inicioUtc = ToUtc(dataInicio);
        var fimUtc = ToUtc(dataFim);
        var despesas = await _repository.ListarPorUsuarioAsync(usuarioId, inicioUtc, fimUtc, ct);
        return despesas.Select(MapToResponse);
    }

    public async Task<DespesaResponse> CriarAsync(Guid usuarioId, DespesaCreateRequest request, CancellationToken ct = default)
    {
        var despesa = new Despesa
        {
            Id = Guid.NewGuid(),
            UsuarioId = usuarioId,
            Valor = request.Valor,
            Data = ToUtc(request.Data),
            Descricao = request.Descricao,
            CategoriaId = request.CategoriaId
        };
        await _repository.InserirAsync(despesa, ct);
        return MapToResponse(despesa);
    }

    public async Task<DespesaResponse?> AtualizarAsync(Guid id, Guid usuarioId, DespesaUpdateRequest request, CancellationToken ct = default)
    {
        var despesa = await _repository.ObterPorIdAsync(id, ct);
        if (despesa is null || despesa.UsuarioId != usuarioId) return null;

        despesa.Valor = request.Valor;
        despesa.Data = ToUtc(request.Data);
        despesa.Descricao = request.Descricao;
        despesa.CategoriaId = request.CategoriaId;
        await _repository.AtualizarAsync(despesa, ct);
        return MapToResponse(despesa);
    }

    public async Task<bool> ExcluirAsync(Guid id, Guid usuarioId, CancellationToken ct = default)
    {
        var despesa = await _repository.ObterPorIdAsync(id, ct);
        if (despesa is null || despesa.UsuarioId != usuarioId) return false;

        await _repository.ExcluirAsync(despesa, ct);
        return true;
    }

    private static DespesaResponse MapToResponse(Despesa d) =>
        new(d.Id, d.UsuarioId, d.Valor, d.Data, d.Descricao, d.CategoriaId, d.Categoria?.Nome, d.DataCriacao);
}
