using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using FinanceControl.Api.Extensions;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
[Authorize]
public class DespesasController : ControllerBase
{
    private readonly IDespesaService _service;

    public DespesasController(IDespesaService service) => _service = service;

    private Guid? UsuarioId => User.GetUsuarioId();

    [HttpGet("{id:guid}")]
    public async Task<ActionResult<DespesaResponse>> Get(Guid id, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid();

        var despesa = await _service.ObterPorIdAsync(id, usuarioId.Value, ct);
        return despesa is null ? NotFound() : Ok(despesa);
    }

    [HttpGet]
    public async Task<ActionResult<IEnumerable<DespesaResponse>>> Listar(
        [FromQuery] DateTime? dataInicio,
        [FromQuery] DateTime? dataFim,
        CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid();

        var despesas = await _service.ListarPorUsuarioAsync(usuarioId.Value, dataInicio, dataFim, ct);
        return Ok(despesas);
    }

    [HttpPost]
    public async Task<ActionResult<DespesaResponse>> Post([FromBody] DespesaCreateRequest request, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid();

        var despesa = await _service.CriarAsync(usuarioId.Value, request, ct);
        return CreatedAtAction(nameof(Get), new { id = despesa.Id }, despesa);
    }

    [HttpPut("{id:guid}")]
    public async Task<ActionResult<DespesaResponse>> Put(Guid id, [FromBody] DespesaUpdateRequest request, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid();

        var despesa = await _service.AtualizarAsync(id, usuarioId.Value, request, ct);
        return despesa is null ? NotFound() : Ok(despesa);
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
