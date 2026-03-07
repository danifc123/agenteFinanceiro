namespace FinanceControl.Service.DTOs;

public record UsuarioResponse(Guid Id, string Nome, string Email, DateTime DataCriacao);

public record UsuarioCreateRequest(string Nome, string Email, string Senha);

public record UsuarioUpdateRequest(string Nome);
