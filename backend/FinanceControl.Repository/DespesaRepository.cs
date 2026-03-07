using FinanceControl.Model;
using FinanceControl.ModelEF;
using Microsoft.EntityFrameworkCore;

namespace FinanceControl.Repository;

public class DespesaRepository : IDespesaRepository
{
    private readonly FinanceControlDbContext _context;

    public DespesaRepository(FinanceControlDbContext context) => _context = context;

    public async Task<Despesa?> ObterPorIdAsync(Guid id, CancellationToken ct = default) =>
        await _context.Despesas
            .Include(d => d.Categoria)
            .FirstOrDefaultAsync(d => d.Id == id, ct);

    public async Task<IEnumerable<Despesa>> ListarPorUsuarioAsync(Guid usuarioId, DateTime? dataInicio = null, DateTime? dataFim = null, CancellationToken ct = default)
    {
        var query = _context.Despesas
            .Include(d => d.Categoria)
            .Where(d => d.UsuarioId == usuarioId);

        if (dataInicio.HasValue)
            query = query.Where(d => d.Data >= dataInicio.Value);
        if (dataFim.HasValue)
            query = query.Where(d => d.Data <= dataFim.Value);

        return await query.OrderByDescending(d => d.Data).ToListAsync(ct);
    }

    public async Task<Despesa> InserirAsync(Despesa despesa, CancellationToken ct = default)
    {
        _context.Despesas.Add(despesa);
        await _context.SaveChangesAsync(ct);
        return despesa;
    }

    public async Task AtualizarAsync(Despesa despesa, CancellationToken ct = default)
    {
        _context.Despesas.Update(despesa);
        await _context.SaveChangesAsync(ct);
    }

    public async Task ExcluirAsync(Despesa despesa, CancellationToken ct = default)
    {
        _context.Despesas.Remove(despesa);
        await _context.SaveChangesAsync(ct);
    }
}
