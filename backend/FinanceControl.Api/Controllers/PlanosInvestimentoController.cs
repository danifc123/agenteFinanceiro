using FinanceControl.Api.Extensions;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
[Authorize]
public class PlanosInvestimentoController : ControllerBase
{
    private readonly IPlanoInvestimentoService _planoService;
    private readonly IInvestimentoService _investimentoService;

    public PlanosInvestimentoController(
        IPlanoInvestimentoService planoService,
        IInvestimentoService investimentoService)
    {
        _planoService = planoService;
        _investimentoService = investimentoService;
    }

    private Guid? UsuarioId => User.GetUsuarioId();

    [HttpGet]
    public async Task<ActionResult<IEnumerable<PlanoInvestimentoListItem>>> Listar(CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();

        var planos = await _planoService.ListarPorUsuarioAsync(usuarioId.Value, ct);
        return Ok(planos);
    }

    [HttpGet("{id:guid}")]
    public async Task<ActionResult<PlanoInvestimentoDetail>> Get(Guid id, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();

        var plano = await _planoService.ObterPorIdAsync(id, usuarioId.Value, ct);
        return plano is null ? NotFound() : Ok(plano);
    }

    [HttpPost]
    public async Task<ActionResult<PlanoInvestimentoDetail>> Post(
        [FromBody] PlanoInvestimentoCreateRequest request,
        CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();

        if (request.PrazoAnos < 1 || (request.ValorInicial <= 0 && request.AporteMensal <= 0))
        {
            return BadRequest("Informe um prazo em anos maior ou igual a 1 e um valor inicial ou aporte mensal maior que zero.");
        }

        var plano = await _planoService.CriarAsync(usuarioId.Value, request, ct);
        return CreatedAtAction(nameof(Get), new { id = plano.Id }, plano);
    }

    /// <summary>
    /// Retorna a recomendação de carteira para um plano de investimento salvo.
    /// </summary>
    [HttpGet("{id:guid}/recomendacao")]
    public async Task<ActionResult<RecomendacaoInvestimentoResponse>> Recomendacao(Guid id, CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();

        var plano = await _planoService.ObterPorIdAsync(id, usuarioId.Value, ct);
        if (plano is null) return NotFound();

        var req = new RecomendacaoInvestimentoRequest(
            plano.PerfilRisco,
            plano.Objetivo,
            plano.PrazoAnos,
            plano.ValorInicial,
            plano.AporteMensal);

        var recomendacao = await _investimentoService.GerarRecomendacaoAsync(usuarioId.Value, req, ct);
        if (recomendacao is null)
        {
            return NotFound("Não foi encontrada uma carteira modelo compatível com este plano.");
        }

        return Ok(recomendacao);
    }
}

