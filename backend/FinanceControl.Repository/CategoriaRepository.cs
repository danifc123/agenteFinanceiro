using FinanceControl.Model;
using FinanceControl.ModelEF;
using Microsoft.EntityFrameworkCore;

namespace FinanceControl.Repository;

public class CategoriaRepository : ICategoriaRepository
{
    private readonly FinanceControlDbContext _context;

    public CategoriaRepository(FinanceControlDbContext context) => _context = context;

    public async Task<Categoria?> ObterPorIdAsync(Guid id, CancellationToken ct = default) =>
        await _context.Categorias.FindAsync([id], ct);

    public async Task<IEnumerable<Categoria>> ListarPorUsuarioAsync(Guid usuarioId, TipoCategoria? tipo = null, CancellationToken ct = default)
    {
        var query = _context.Categorias.Where(c => c.UsuarioId == usuarioId);
        if (tipo.HasValue)
            query = query.Where(c => c.Tipo == tipo.Value);
        return await query.OrderBy(c => c.Nome).ToListAsync(ct);
    }

    public async Task<IEnumerable<Categoria>> ListarSistemaAsync(TipoCategoria? tipo = null, CancellationToken ct = default)
    {
        var query = _context.Categorias.Where(c => c.UsuarioId == null);
        if (tipo.HasValue)
            query = query.Where(c => c.Tipo == tipo.Value);
        return await query.OrderBy(c => c.Nome).ToListAsync(ct);
    }

    public async Task<Categoria> InserirAsync(Categoria categoria, CancellationToken ct = default)
    {
        _context.Categorias.Add(categoria);
        await _context.SaveChangesAsync(ct);
        return categoria;
    }

    public async Task AtualizarAsync(Categoria categoria, CancellationToken ct = default)
    {
        _context.Categorias.Update(categoria);
        await _context.SaveChangesAsync(ct);
    }

    public async Task ExcluirAsync(Categoria categoria, CancellationToken ct = default)
    {
        _context.Categorias.Remove(categoria);
        await _context.SaveChangesAsync(ct);
    }
}
