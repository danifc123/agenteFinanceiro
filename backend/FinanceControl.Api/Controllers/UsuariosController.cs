using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using FinanceControl.Api.Extensions;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
[Authorize]
public class UsuariosController : ControllerBase
{
    private readonly IUsuarioService _service;

    public UsuariosController(IUsuarioService service) => _service = service;

    /// <summary>
    /// Lista todos os usuários. Apenas Root.
    /// </summary>
    [HttpGet]
    [Authorize(Policy = "Root")]
    public async Task<ActionResult<IEnumerable<UsuarioResponse>>> Listar(CancellationToken ct)
    {
        var usuarios = await _service.ListarTodosAsync(ct);
        return Ok(usuarios);
    }

    /// <summary>
    /// Obtém usuário por Id. Próprio usuário ou Root.
    /// </summary>
    [HttpGet("{id:guid}")]
    public async Task<ActionResult<UsuarioResponse>> Get(Guid id, CancellationToken ct)
    {
        var currentId = User.GetUsuarioId();
        if (currentId is null) return Unauthorized();
        if (!User.IsRoot() && currentId != id) return Forbid();

        var usuario = await _service.ObterPorIdAsync(id, ct);
        return usuario is null ? NotFound() : Ok(usuario);
    }

    /// <summary>
    /// Atualiza usuário. Próprio usuário ou Root (Root não acessa dados financeiros, apenas este cadastro).
    /// </summary>
    [HttpPut("{id:guid}")]
    public async Task<ActionResult<UsuarioResponse>> Put(Guid id, [FromBody] UsuarioUpdateRequest request, CancellationToken ct)
    {
        var currentId = User.GetUsuarioId();
        if (currentId is null) return Unauthorized();
        if (!User.IsRoot() && currentId != id) return Forbid();

        var usuario = await _service.AtualizarAsync(id, request, ct);
        return usuario is null ? NotFound() : Ok(usuario);
    }
}
