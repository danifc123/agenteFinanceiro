using Microsoft.AspNetCore.Mvc;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class UsuariosController : ControllerBase
{
    private readonly IUsuarioService _service;

    public UsuariosController(IUsuarioService service) => _service = service;

    [HttpGet("{id:guid}")]
    public async Task<ActionResult<UsuarioResponse>> Get(Guid id, CancellationToken ct)
    {
        var usuario = await _service.ObterPorIdAsync(id, ct);
        return usuario is null ? NotFound() : Ok(usuario);
    }

    [HttpGet("por-email/{email}")]
    public async Task<ActionResult<UsuarioResponse>> GetPorEmail(string email, CancellationToken ct)
    {
        var usuario = await _service.ObterPorEmailAsync(email, ct);
        return usuario is null ? NotFound() : Ok(usuario);
    }

    [HttpPost]
    public async Task<ActionResult<UsuarioResponse>> Post([FromBody] UsuarioCreateRequest request, CancellationToken ct)
    {
        try
        {
            var usuario = await _service.CriarAsync(request, ct);
            return CreatedAtAction(nameof(Get), new { id = usuario.Id }, usuario);
        }
        catch (InvalidOperationException ex)
        {
            return BadRequest(ex.Message);
        }
    }

    [HttpPut("{id:guid}")]
    public async Task<ActionResult<UsuarioResponse>> Put(Guid id, [FromBody] UsuarioUpdateRequest request, CancellationToken ct)
    {
        var usuario = await _service.AtualizarAsync(id, request, ct);
        return usuario is null ? NotFound() : Ok(usuario);
    }
}
