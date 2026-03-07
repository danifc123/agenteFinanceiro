using FinanceControl.Model;

namespace FinanceControl.Service.DTOs;

public record CategoriaResponse(Guid Id, string Nome, TipoCategoria Tipo, Guid? UsuarioId);

public record CategoriaCreateRequest(string Nome, TipoCategoria Tipo, Guid? UsuarioId = null);

public record CategoriaUpdateRequest(string Nome);
