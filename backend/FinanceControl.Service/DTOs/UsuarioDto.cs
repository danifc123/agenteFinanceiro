using FinanceControl.Model;

namespace FinanceControl.Service.DTOs;

public record UsuarioResponse(Guid Id, string Nome, string Email, TipoUsuario TipoUsuario, DateTime DataCriacao);

public record UsuarioCreateRequest(string Nome, string Email, string Senha);

public record UsuarioUpdateRequest(string Nome);

public record LoginRequest(string Email, string Senha);

public record LoginResponse(string Token, UsuarioResponse Usuario);

public record EsqueciSenhaRequest(string Email);
