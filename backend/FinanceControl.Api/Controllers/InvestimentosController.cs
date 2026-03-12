using FinanceControl.Api.Extensions;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
[Authorize]
public class InvestimentosController : ControllerBase
{
    private readonly IInvestimentoService _investimentoService;

    public InvestimentosController(IInvestimentoService investimentoService)
    {
        _investimentoService = investimentoService;
    }

    private Guid? UsuarioId => User.GetUsuarioId();

    /// <summary>
    /// Gera uma recomendação de carteira modelo de investimentos para o usuário autenticado,
    /// com base em perfil de risco, objetivo, prazo e capacidade de aporte.
    /// </summary>
    [HttpPost("recomendacao")]
    public async Task<ActionResult<RecomendacaoInvestimentoResponse>> GerarRecomendacao(
        [FromBody] RecomendacaoInvestimentoRequest request,
        CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();

        var resultado = await _investimentoService.GerarRecomendacaoAsync(usuarioId.Value, request, ct);

        if (resultado is null)
        {
            return NotFound("Não foi encontrada uma carteira modelo compatível com os parâmetros informados.");
        }

        return Ok(resultado);
    }
}

