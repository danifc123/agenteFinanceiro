using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using FinanceControl.Api.Services;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class AuthController : ControllerBase
{
    private readonly IUsuarioService _usuarioService;
    private readonly IJwtService _jwtService;

    public AuthController(IUsuarioService usuarioService, IJwtService jwtService)
    {
        _usuarioService = usuarioService;
        _jwtService = jwtService;
    }

    /// <summary>
    /// Esqueci minha senha: envia instruções por e-mail (por segurança sempre retorna sucesso se o payload for válido).
    /// O envio de e-mail pode ser implementado depois; por ora apenas valida o formato e retorna OK.
    /// </summary>
    [HttpPost("esqueci-senha")]
    [AllowAnonymous]
    public async Task<IActionResult> EsqueciSenha([FromBody] EsqueciSenhaRequest request, CancellationToken ct)
    {
        if (string.IsNullOrWhiteSpace(request.Email))
            return BadRequest("Informe o e-mail.");

        var usuario = await _usuarioService.ObterPorEmailAsync(request.Email.Trim(), ct);
        if (usuario is not null)
        {
            // TODO: gerar token de redefinição, salvar no banco e enviar e-mail com link
            // Por ora não envia e-mail; quando implementar, usar o e-mail do usuário
        }

        return Ok(new { mensagem = "Se existir uma conta com este e-mail, você receberá instruções para redefinir a senha." });
    }

    /// <summary>
    /// Login: retorna o token JWT e os dados do usuário. Root não tem acesso a dados financeiros de clientes.
    /// </summary>
    [HttpPost("login")]
    [AllowAnonymous]
    public async Task<ActionResult<LoginResponse>> Login([FromBody] LoginRequest request, CancellationToken ct)
    {
        var usuario = await _usuarioService.LoginAsync(request.Email, request.Senha, ct);
        if (usuario is null)
            return Unauthorized("Email ou senha inválidos.");

        var token = _jwtService.GenerateToken(usuario.Id, usuario.Email, usuario.TipoUsuario);
        return Ok(new LoginResponse(token, usuario));
    }

    /// <summary>
    /// Registro de novo usuário (sempre como Normal). Retorna usuário e token.
    /// </summary>
    [HttpPost("registro")]
    [AllowAnonymous]
    public async Task<ActionResult<LoginResponse>> Registro([FromBody] UsuarioCreateRequest request, CancellationToken ct)
    {
        try
        {
            var usuario = await _usuarioService.CriarAsync(request, ct);
            var token = _jwtService.GenerateToken(usuario.Id, usuario.Email, usuario.TipoUsuario);
            return Ok(new LoginResponse(token, usuario));
        }
        catch (InvalidOperationException ex)
        {
            return BadRequest(ex.Message);
        }
    }
}
