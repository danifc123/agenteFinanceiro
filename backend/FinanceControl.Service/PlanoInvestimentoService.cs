using FinanceControl.Model;
using FinanceControl.ModelEF;
using FinanceControl.Service.DTOs;
using Microsoft.EntityFrameworkCore;

namespace FinanceControl.Service;

public class PlanoInvestimentoService : IPlanoInvestimentoService
{
    private readonly FinanceControlDbContext _db;

    public PlanoInvestimentoService(FinanceControlDbContext db)
    {
        _db = db;
    }

    public async Task<IEnumerable<PlanoInvestimentoListItem>> ListarPorUsuarioAsync(
        Guid usuarioId,
        CancellationToken ct = default)
    {
        return await _db.PlanosInvestimento
            .AsNoTracking()
            .Where(p => p.UsuarioId == usuarioId)
            .OrderByDescending(p => p.CriadoEm)
            .Select(p => new PlanoInvestimentoListItem(
                p.Id,
                p.Nome,
                p.ValorInicial,
                p.AporteMensal,
                p.TaxaAnual,
                p.PrazoAnos,
                p.CriadoEm,
                p.PerfilRisco,
                p.Objetivo))
            .ToListAsync(ct);
    }

    public async Task<PlanoInvestimentoDetail?> ObterPorIdAsync(
        Guid id,
        Guid usuarioId,
        CancellationToken ct = default)
    {
        return await _db.PlanosInvestimento
            .AsNoTracking()
            .Where(p => p.Id == id && p.UsuarioId == usuarioId)
            .Select(p => new PlanoInvestimentoDetail(
                p.Id,
                p.Nome,
                p.ValorInicial,
                p.AporteMensal,
                p.TaxaAnual,
                p.PrazoAnos,
                p.CriadoEm,
                p.PerfilRisco,
                p.Objetivo))
            .FirstOrDefaultAsync(ct);
    }

    public async Task<PlanoInvestimentoDetail> CriarAsync(
        Guid usuarioId,
        PlanoInvestimentoCreateRequest request,
        CancellationToken ct = default)
    {
        var entity = new PlanoInvestimento
        {
            Id = Guid.NewGuid(),
            UsuarioId = usuarioId,
            Nome = string.IsNullOrWhiteSpace(request.Nome)
                ? "Plano de investimento"
                : request.Nome.Trim(),
            ValorInicial = request.ValorInicial,
            AporteMensal = request.AporteMensal,
            TaxaAnual = request.TaxaAnual,
            PrazoAnos = request.PrazoAnos,
            PerfilRisco = request.PerfilRisco,
            Objetivo = request.Objetivo,
            CriadoEm = DateTime.UtcNow
        };

        _db.PlanosInvestimento.Add(entity);
        await _db.SaveChangesAsync(ct);

        return new PlanoInvestimentoDetail(
            entity.Id,
            entity.Nome,
            entity.ValorInicial,
            entity.AporteMensal,
            entity.TaxaAnual,
            entity.PrazoAnos,
            entity.CriadoEm,
            entity.PerfilRisco,
            entity.Objetivo);
    }
}

