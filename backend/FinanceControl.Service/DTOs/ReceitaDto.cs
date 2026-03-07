namespace FinanceControl.Service.DTOs;

public record ReceitaResponse(
    Guid Id,
    Guid UsuarioId,
    decimal Valor,
    DateTime Data,
    string Descricao,
    Guid? CategoriaId,
    string? CategoriaNome,
    DateTime DataCriacao);

public record ReceitaCreateRequest(decimal Valor, DateTime Data, string Descricao, Guid? CategoriaId = null);

public record ReceitaUpdateRequest(decimal Valor, DateTime Data, string Descricao, Guid? CategoriaId = null);
