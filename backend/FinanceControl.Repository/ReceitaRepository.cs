using FinanceControl.Model;
using FinanceControl.ModelEF;
using Microsoft.EntityFrameworkCore;

namespace FinanceControl.Repository;

public class ReceitaRepository : IReceitaRepository
{
    private readonly FinanceControlDbContext _context;

    public ReceitaRepository(FinanceControlDbContext context) => _context = context;

    public async Task<Receita?> ObterPorIdAsync(Guid id, CancellationToken ct = default) =>
        await _context.Receitas
            .Include(r => r.Categoria)
            .FirstOrDefaultAsync(r => r.Id == id, ct);

    public async Task<IEnumerable<Receita>> ListarPorUsuarioAsync(Guid usuarioId, DateTime? dataInicio = null, DateTime? dataFim = null, CancellationToken ct = default)
    {
        var query = _context.Receitas
            .Include(r => r.Categoria)
            .Where(r => r.UsuarioId == usuarioId);

        if (dataInicio.HasValue)
            query = query.Where(r => r.Data >= dataInicio.Value);
        if (dataFim.HasValue)
            query = query.Where(r => r.Data <= dataFim.Value);

        return await query.OrderByDescending(r => r.Data).ToListAsync(ct);
    }

    public async Task<Receita> InserirAsync(Receita receita, CancellationToken ct = default)
    {
        _context.Receitas.Add(receita);
        await _context.SaveChangesAsync(ct);
        return receita;
    }

    public async Task AtualizarAsync(Receita receita, CancellationToken ct = default)
    {
        _context.Receitas.Update(receita);
        await _context.SaveChangesAsync(ct);
    }

    public async Task ExcluirAsync(Receita receita, CancellationToken ct = default)
    {
        _context.Receitas.Remove(receita);
        await _context.SaveChangesAsync(ct);
    }
}
