using FinanceControl.Model;
using FinanceControl.ModelEF;
using Microsoft.EntityFrameworkCore;

namespace FinanceControl.Repository;

public class UsuarioRepository : IUsuarioRepository
{
    private readonly FinanceControlDbContext _context;

    public UsuarioRepository(FinanceControlDbContext context) => _context = context;

    public async Task<Usuario?> ObterPorIdAsync(Guid id, CancellationToken ct = default) =>
        await _context.Usuarios.FindAsync([id], ct);

    public async Task<Usuario?> ObterPorEmailAsync(string email, CancellationToken ct = default) =>
        await _context.Usuarios.FirstOrDefaultAsync(u => u.Email == email, ct);

    public async Task<IEnumerable<Usuario>> ListarTodosAsync(CancellationToken ct = default) =>
        await _context.Usuarios.OrderBy(u => u.Nome).ToListAsync(ct);

    public async Task<Usuario> InserirAsync(Usuario usuario, CancellationToken ct = default)
    {
        _context.Usuarios.Add(usuario);
        await _context.SaveChangesAsync(ct);
        return usuario;
    }

    public async Task AtualizarAsync(Usuario usuario, CancellationToken ct = default)
    {
        _context.Usuarios.Update(usuario);
        await _context.SaveChangesAsync(ct);
    }
}
