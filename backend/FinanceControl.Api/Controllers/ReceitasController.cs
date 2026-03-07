using Microsoft.AspNetCore.Mvc;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/usuarios/{usuarioId:guid}/[controller]")]
public class ReceitasController : ControllerBase
{
    private readonly IReceitaService _service;

    public ReceitasController(IReceitaService service) => _service = service;

    [HttpGet("{id:guid}")]
    public async Task<ActionResult<ReceitaResponse>> Get(Guid usuarioId, Guid id, CancellationToken ct)
    {
        var receita = await _service.ObterPorIdAsync(id, usuarioId, ct);
        return receita is null ? NotFound() : Ok(receita);
    }

    [HttpGet]
    public async Task<ActionResult<IEnumerable<ReceitaResponse>>> Listar(
        Guid usuarioId,
        [FromQuery] DateTime? dataInicio,
        [FromQuery] DateTime? dataFim,
        CancellationToken ct)
    {
        var receitas = await _service.ListarPorUsuarioAsync(usuarioId, dataInicio, dataFim, ct);
        return Ok(receitas);
    }

    [HttpPost]
    public async Task<ActionResult<ReceitaResponse>> Post(Guid usuarioId, [FromBody] ReceitaCreateRequest request, CancellationToken ct)
    {
        var receita = await _service.CriarAsync(usuarioId, request, ct);
        return CreatedAtAction(nameof(Get), new { usuarioId, id = receita.Id }, receita);
    }

    [HttpPut("{id:guid}")]
    public async Task<ActionResult<ReceitaResponse>> Put(Guid usuarioId, Guid id, [FromBody] ReceitaUpdateRequest request, CancellationToken ct)
    {
        var receita = await _service.AtualizarAsync(id, usuarioId, request, ct);
        return receita is null ? NotFound() : Ok(receita);
    }

    [HttpDelete("{id:guid}")]
    public async Task<ActionResult> Delete(Guid usuarioId, Guid id, CancellationToken ct)
    {
        var excluido = await _service.ExcluirAsync(id, usuarioId, ct);
        return excluido ? NoContent() : NotFound();
    }
}
