using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using FinanceControl.Model;
using FinanceControl.Api.Extensions;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
[Authorize]
public class CategoriasController : ControllerBase
{
    private readonly ICategoriaService _service;

    public CategoriasController(ICategoriaService service) => _service = service;

    private Guid? UsuarioId => User.GetUsuarioId();

    [HttpGet("{id:guid}")]
    public async Task<ActionResult<CategoriaResponse>> Get(Guid id, CancellationToken ct)
    {
        var cat = await _service.ObterPorIdAsync(id, ct);
        if (cat is null) return NotFound();
        // Categoria do sistema (UsuarioId null) ou própria do usuário
        if (cat.UsuarioId.HasValue && cat.UsuarioId != UsuarioId && !User.IsRoot())
            return Forbid();
        return Ok(cat);
    }

    /// <summary>
    /// Categorias do usuário logado (Root não tem categorias próprias de cliente).
    /// </summary>
    [HttpGet("minhas")]
    public async Task<ActionResult<IEnumerable<CategoriaResponse>>> ListarMinhas([FromQuery] TipoCategoria? tipo, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Ok(Array.Empty<CategoriaResponse>()); // Root não tem dados de cliente

        var categorias = await _service.ListarPorUsuarioAsync(usuarioId.Value, tipo, ct);
        return Ok(categorias);
    }

    /// <summary>
    /// Categorias padrão do sistema (todas podem usar).
    /// </summary>
    [HttpGet("sistema")]
    public async Task<ActionResult<IEnumerable<CategoriaResponse>>> ListarSistema([FromQuery] TipoCategoria? tipo, CancellationToken ct)
    {
        var categorias = await _service.ListarSistemaAsync(tipo, ct);
        return Ok(categorias);
    }

    [HttpPost]
    public async Task<ActionResult<CategoriaResponse>> Post([FromBody] CategoriaCreateRequest request, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();
        if (User.IsRoot()) return Forbid(); // Root não cria categorias de cliente

        var cat = await _service.CriarAsync(request with { UsuarioId = usuarioId }, ct);
        return CreatedAtAction(nameof(Get), new { id = cat.Id }, cat);
    }

    [HttpPut("{id:guid}")]
    public async Task<ActionResult<CategoriaResponse>> Put(Guid id, [FromBody] CategoriaUpdateRequest request, CancellationToken ct)
    {
        var cat = await _service.ObterPorIdAsync(id, ct);
        if (cat is null) return NotFound();
        if (cat.UsuarioId.HasValue && cat.UsuarioId != UsuarioId && !User.IsRoot()) return Forbid();

        var atualizado = await _service.AtualizarAsync(id, request, ct);
        return atualizado is null ? NotFound() : Ok(atualizado);
    }

    [HttpDelete("{id:guid}")]
    public async Task<ActionResult> Delete(Guid id, CancellationToken ct)
    {
        var cat = await _service.ObterPorIdAsync(id, ct);
        if (cat is null) return NotFound();
        if (cat.UsuarioId is null) return BadRequest("Não é possível excluir categoria do sistema.");
        if (cat.UsuarioId != UsuarioId && !User.IsRoot()) return Forbid();

        var excluido = await _service.ExcluirAsync(id, ct);
        return excluido ? NoContent() : NotFound();
    }
}
