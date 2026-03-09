using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using FinanceControl.Api.Extensions;
using FinanceControl.Service;
using FinanceControl.Service.DTOs;

namespace FinanceControl.Api.Controllers;

[ApiController]
[Route("api/[controller]")]
[Authorize]
public class DashboardController : ControllerBase
{
    private readonly IReceitaService _receitaService;
    private readonly IDespesaService _despesaService;

    public DashboardController(IReceitaService receitaService, IDespesaService despesaService)
    {
        _receitaService = receitaService;
        _despesaService = despesaService;
    }

    private Guid? UsuarioId => User.GetUsuarioId();

    /// <summary>
    /// Retorna o resumo mensal (receitas, despesas, economizado) para os últimos 12 meses.
    /// </summary>
    [HttpGet("resumo-mensal")]
    public async Task<ActionResult<IEnumerable<ResumoMensalDto>>> ResumoMensal(
        [FromQuery] int? ultimosMeses,
        CancellationToken ct)
    {
        var usuarioId = UsuarioId;
        if (usuarioId is null) return Unauthorized();

        var meses = ultimosMeses ?? 12;
        var hoje = DateTime.UtcNow.Date;
        // Considera lançamentos desde (hoje - N meses) até qualquer data futura,
        // para permitir previsões e planejamentos.
        var dataInicio = hoje.AddMonths(-meses);

        var receitas = await _receitaService.ListarPorUsuarioAsync(usuarioId.Value, dataInicio, null, ct);
        var despesas = await _despesaService.ListarPorUsuarioAsync(usuarioId.Value, dataInicio, null, ct);

        var porMes = new Dictionary<(int Ano, int Mes), (decimal Receitas, decimal Despesas)>();

        foreach (var r in receitas)
        {
            var key = (r.Data.Year, r.Data.Month);
            if (!porMes.TryGetValue(key, out var v)) v = (0, 0);
            porMes[key] = (v.Receitas + r.Valor, v.Despesas);
        }

        foreach (var d in despesas)
        {
            var key = (d.Data.Year, d.Data.Month);
            if (!porMes.TryGetValue(key, out var v)) v = (0, 0);
            porMes[key] = (v.Receitas, v.Despesas + d.Valor);
        }

        var resultado = porMes
            .OrderBy(x => x.Key.Ano).ThenBy(x => x.Key.Mes)
            .Select(x => new ResumoMensalDto(
                x.Key.Ano,
                x.Key.Mes,
                x.Value.Receitas,
                x.Value.Despesas,
                x.Value.Receitas - x.Value.Despesas))
            .ToList();

        return Ok(resultado);
    }
}
