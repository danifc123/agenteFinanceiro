namespace FinanceControl.Service.DTOs;

public record DespesaResponse(
    Guid Id,
    Guid UsuarioId,
    decimal Valor,
    DateTime Data,
    string Descricao,
    Guid? CategoriaId,
    string? CategoriaNome,
    DateTime DataCriacao);

public record DespesaCreateRequest(decimal Valor, DateTime Data, string Descricao, Guid? CategoriaId = null);

public record DespesaUpdateRequest(decimal Valor, DateTime Data, string Descricao, Guid? CategoriaId = null);
