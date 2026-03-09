using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using FinanceControl.Api.Extensions;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
[Authorize]
public class ReceitasController : ControllerBase
{
    private readonly IReceitaService _service;

    public ReceitasController(IReceitaService service) => _service = service;

    private Guid? UsuarioId => User.GetUsuarioId();

    [HttpGet("{id:guid}")]
    public async Task<ActionResult<ReceitaResponse>> Get(Guid id, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid(); // Root não acessa dados de clientes

        var receita = await _service.ObterPorIdAsync(id, usuarioId.Value, ct);
        return receita is null ? NotFound() : Ok(receita);
    }

    [HttpGet]
    public async Task<ActionResult<IEnumerable<ReceitaResponse>>> Listar(
        [FromQuery] DateTime? dataInicio,
        [FromQuery] DateTime? dataFim,
        CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid();

        var receitas = await _service.ListarPorUsuarioAsync(usuarioId.Value, dataInicio, dataFim, ct);
        return Ok(receitas);
    }

    [HttpPost]
    public async Task<ActionResult<ReceitaResponse>> Post([FromBody] ReceitaCreateRequest request, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid();

        var receita = await _service.CriarAsync(usuarioId.Value, request, ct);
        return CreatedAtAction(nameof(Get), new { id = receita.Id }, receita);
    }

    [HttpPut("{id:guid}")]
    public async Task<ActionResult<ReceitaResponse>> Put(Guid id, [FromBody] ReceitaUpdateRequest request, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid();

        var receita = await _service.AtualizarAsync(id, usuarioId.Value, request, ct);
        return receita is null ? NotFound() : Ok(receita);
    }

    [HttpDelete("{id:guid}")]
    public async Task<ActionResult> Delete(Guid id, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid();

        var excluido = await _service.ExcluirAsync(id, usuarioId.Value, ct);
        return excluido ? NoContent() : NotFound();
    }
}
