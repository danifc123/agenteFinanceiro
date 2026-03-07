using Microsoft.AspNetCore.Mvc;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/usuarios/{usuarioId:guid}/[controller]")]
public class DespesasController : ControllerBase
{
    private readonly IDespesaService _service;

    public DespesasController(IDespesaService service) => _service = service;

    [HttpGet("{id:guid}")]
    public async Task<ActionResult<DespesaResponse>> Get(Guid usuarioId, Guid id, CancellationToken ct)
    {
        var despesa = await _service.ObterPorIdAsync(id, usuarioId, ct);
        return despesa is null ? NotFound() : Ok(despesa);
    }

    [HttpGet]
    public async Task<ActionResult<IEnumerable<DespesaResponse>>> Listar(
        Guid usuarioId,
        [FromQuery] DateTime? dataInicio,
        [FromQuery] DateTime? dataFim,
        CancellationToken ct)
    {
        var despesas = await _service.ListarPorUsuarioAsync(usuarioId, dataInicio, dataFim, ct);
        return Ok(despesas);
    }

    [HttpPost]
    public async Task<ActionResult<DespesaResponse>> Post(Guid usuarioId, [FromBody] DespesaCreateRequest request, CancellationToken ct)
    {
        var despesa = await _service.CriarAsync(usuarioId, request, ct);
        return CreatedAtAction(nameof(Get), new { usuarioId, id = despesa.Id }, despesa);
    }

    [HttpPut("{id:guid}")]
    public async Task<ActionResult<DespesaResponse>> Put(Guid usuarioId, Guid id, [FromBody] DespesaUpdateRequest request, CancellationToken ct)
    {
        var despesa = await _service.AtualizarAsync(id, usuarioId, request, ct);
        return despesa is null ? NotFound() : Ok(despesa);
    }

    [HttpDelete("{id:guid}")]
    public async Task<ActionResult> Delete(Guid usuarioId, Guid id, CancellationToken ct)
    {
        var excluido = await _service.ExcluirAsync(id, usuarioId, ct);
        return excluido ? NoContent() : NotFound();
    }
}
