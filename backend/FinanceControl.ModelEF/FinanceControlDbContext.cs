using Microsoft.EntityFrameworkCore;
using FinanceControl.Model;

namespace FinanceControl.ModelEF;

/// <summary>
/// Contexto do Entity Framework para o banco de dados do sistema de controle financeiro.
/// </summary>
public class FinanceControlDbContext : DbContext
{
    public FinanceControlDbContext(DbContextOptions<FinanceControlDbContext> options)
        : base(options)
    {
    }

    public DbSet<Usuario> Usuarios => Set<Usuario>();
    public DbSet<Categoria> Categorias => Set<Categoria>();
    public DbSet<Receita> Receitas => Set<Receita>();
    public DbSet<Despesa> Despesas => Set<Despesa>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        base.OnModelCreating(modelBuilder);

        modelBuilder.Entity<Usuario>(entity =>
        {
            entity.HasKey(e => e.Id);
            entity.HasIndex(e => e.Email).IsUnique();
            entity.Property(e => e.Nome).HasMaxLength(200);
            entity.Property(e => e.Email).HasMaxLength(256);
            entity.Property(e => e.TipoUsuario).HasDefaultValue(TipoUsuario.Normal);
        });

        modelBuilder.Entity<Categoria>(entity =>
        {
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Nome).HasMaxLength(100);
            entity.HasOne(e => e.Usuario)
                .WithMany(u => u.Categorias)
                .HasForeignKey(e => e.UsuarioId)
                .OnDelete(DeleteBehavior.Cascade);
        });

        modelBuilder.Entity<Receita>(entity =>
        {
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Valor).HasPrecision(18, 2);
            entity.Property(e => e.Descricao).HasMaxLength(500);
            entity.HasOne(e => e.Usuario)
                .WithMany(u => u.Receitas)
                .HasForeignKey(e => e.UsuarioId)
                .OnDelete(DeleteBehavior.Cascade);
            entity.HasOne(e => e.Categoria)
                .WithMany(c => c.Receitas)
                .HasForeignKey(e => e.CategoriaId)
                .OnDelete(DeleteBehavior.SetNull);
        });

        modelBuilder.Entity<Despesa>(entity =>
        {
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Valor).HasPrecision(18, 2);
            entity.Property(e => e.Descricao).HasMaxLength(500);
            entity.HasOne(e => e.Usuario)
                .WithMany(u => u.Despesas)
                .HasForeignKey(e => e.UsuarioId)
                .OnDelete(DeleteBehavior.Cascade);
            entity.HasOne(e => e.Categoria)
                .WithMany(c => c.Despesas)
                .HasForeignKey(e => e.CategoriaId)
                .OnDelete(DeleteBehavior.SetNull);
        });

        // Categorias padrão do sistema (UsuarioId = null)
        modelBuilder.Entity<Categoria>().HasData(
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111101"), Nome = "Alimentação", Tipo = TipoCategoria.Despesa, UsuarioId = null },
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111102"), Nome = "Transporte", Tipo = TipoCategoria.Despesa, UsuarioId = null },
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111103"), Nome = "Lazer", Tipo = TipoCategoria.Despesa, UsuarioId = null },
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111104"), Nome = "Saúde", Tipo = TipoCategoria.Despesa, UsuarioId = null },
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111105"), Nome = "Moradia", Tipo = TipoCategoria.Despesa, UsuarioId = null },
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111106"), Nome = "Educação", Tipo = TipoCategoria.Despesa, UsuarioId = null },
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111107"), Nome = "Salário", Tipo = TipoCategoria.Receita, UsuarioId = null },
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111108"), Nome = "Freelance", Tipo = TipoCategoria.Receita, UsuarioId = null },
            new Categoria { Id = Guid.Parse("11111111-1111-1111-1111-111111111109"), Nome = "Investimentos", Tipo = TipoCategoria.Receita, UsuarioId = null }
        );
    }
}
