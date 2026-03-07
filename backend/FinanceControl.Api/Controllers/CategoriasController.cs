using Microsoft.AspNetCore.Mvc;
using FinanceControl.Model;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
public class CategoriasController : ControllerBase
{
    private readonly ICategoriaService _service;

    public CategoriasController(ICategoriaService service) => _service = service;

    [HttpGet("{id:guid}")]
    public async Task<ActionResult<CategoriaResponse>> Get(Guid id, CancellationToken ct)
    {
        var cat = await _service.ObterPorIdAsync(id, ct);
        return cat is null ? NotFound() : Ok(cat);
    }

    [HttpGet("usuario/{usuarioId:guid}")]
    public async Task<ActionResult<IEnumerable<CategoriaResponse>>> ListarPorUsuario(Guid usuarioId, [FromQuery] TipoCategoria? tipo, CancellationToken ct)
    {
        var categorias = await _service.ListarPorUsuarioAsync(usuarioId, tipo, ct);
        return Ok(categorias);
    }

    [HttpGet("sistema")]
    public async Task<ActionResult<IEnumerable<CategoriaResponse>>> ListarSistema([FromQuery] TipoCategoria? tipo, CancellationToken ct)
    {
        var categorias = await _service.ListarSistemaAsync(tipo, ct);
        return Ok(categorias);
    }

    [HttpPost]
    public async Task<ActionResult<CategoriaResponse>> Post([FromBody] CategoriaCreateRequest request, CancellationToken ct)
    {
        var cat = await _service.CriarAsync(request, ct);
        return CreatedAtAction(nameof(Get), new { id = cat.Id }, cat);
    }

    [HttpPut("{id:guid}")]
    public async Task<ActionResult<CategoriaResponse>> Put(Guid id, [FromBody] CategoriaUpdateRequest request, CancellationToken ct)
    {
        var cat = await _service.AtualizarAsync(id, request, ct);
        return cat is null ? NotFound() : Ok(cat);
    }

    [HttpDelete("{id:guid}")]
    public async Task<ActionResult> Delete(Guid id, CancellationToken ct)
    {
        var excluido = await _service.ExcluirAsync(id, ct);
        return excluido ? NoContent() : NotFound();
    }
}
