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
    public DbSet<CarteiraModelo> CarteirasModelo => Set<CarteiraModelo>();
    public DbSet<CarteiraModeloClasse> CarteirasModeloClasses => Set<CarteiraModeloClasse>();
    public DbSet<PlanoInvestimento> PlanosInvestimento => Set<PlanoInvestimento>();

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

        modelBuilder.Entity<CarteiraModelo>(entity =>
        {
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Nome).HasMaxLength(200);
            entity.Property(e => e.Descricao).HasMaxLength(1000);
        });

        modelBuilder.Entity<CarteiraModeloClasse>(entity =>
        {
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Percentual).HasPrecision(5, 2);

            entity.HasOne(e => e.CarteiraModelo)
                .WithMany(c => c.Classes)
                .HasForeignKey(e => e.CarteiraModeloId)
                .OnDelete(DeleteBehavior.Cascade);
        });

        modelBuilder.Entity<PlanoInvestimento>(entity =>
        {
            entity.HasKey(e => e.Id);
            entity.Property(e => e.Nome).HasMaxLength(200);
            entity.Property(e => e.ValorInicial).HasPrecision(18, 2);
            entity.Property(e => e.AporteMensal).HasPrecision(18, 2);
            entity.Property(e => e.TaxaAnual).HasPrecision(5, 2);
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

        // Carteiras modelo padrão para recomendações de investimento
        var carteiraReservaConservadora = new CarteiraModelo
        {
            Id = Guid.Parse("22222222-2222-2222-2222-222222222201"),
            Nome = "Reserva de emergência conservadora",
            Descricao = "Carteira focada em liquidez e segurança para reserva de emergência em até 2 anos.",
            PerfilRisco = PerfilRisco.Conservador,
            Objetivo = ObjetivoInvestimento.ReservaEmergencia,
            PrazoMinAnos = 0,
            PrazoMaxAnos = 2
        };

        var carteiraMedioPrazoModerada = new CarteiraModelo
        {
            Id = Guid.Parse("22222222-2222-2222-2222-222222222202"),
            Nome = "Objetivo de médio prazo moderado",
            Descricao = "Carteira equilibrada para objetivos em 3 a 7 anos, combinando renda fixa e um pouco de renda variável.",
            PerfilRisco = PerfilRisco.Moderado,
            Objetivo = ObjetivoInvestimento.MedioPrazo,
            PrazoMinAnos = 3,
            PrazoMaxAnos = 7
        };

        var carteiraLongoPrazoAgressiva = new CarteiraModelo
        {
            Id = Guid.Parse("22222222-2222-2222-2222-222222222203"),
            Nome = "Aposentadoria de longo prazo agressiva",
            Descricao = "Carteira voltada para crescimento de patrimônio no longo prazo (8+ anos), com maior exposição à renda variável.",
            PerfilRisco = PerfilRisco.Agressivo,
            Objetivo = ObjetivoInvestimento.AposentadoriaLongoPrazo,
            PrazoMinAnos = 8,
            PrazoMaxAnos = null
        };

        modelBuilder.Entity<CarteiraModelo>().HasData(
            carteiraReservaConservadora,
            carteiraMedioPrazoModerada,
            carteiraLongoPrazoAgressiva
        );

        modelBuilder.Entity<CarteiraModeloClasse>().HasData(
            // Reserva de emergência conservadora (até 2 anos)
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333301"),
                CarteiraModeloId = carteiraReservaConservadora.Id,
                ClasseAtivo = ClasseAtivo.PosFixadoSelic,
                Percentual = 70m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333302"),
                CarteiraModeloId = carteiraReservaConservadora.Id,
                ClasseAtivo = ClasseAtivo.PosFixadoCDI,
                Percentual = 20m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333303"),
                CarteiraModeloId = carteiraReservaConservadora.Id,
                ClasseAtivo = ClasseAtivo.Caixa,
                Percentual = 10m
            },

            // Objetivo de médio prazo moderado (3 a 7 anos)
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333304"),
                CarteiraModeloId = carteiraMedioPrazoModerada.Id,
                ClasseAtivo = ClasseAtivo.PosFixadoCDI,
                Percentual = 40m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333305"),
                CarteiraModeloId = carteiraMedioPrazoModerada.Id,
                ClasseAtivo = ClasseAtivo.IPCA,
                Percentual = 30m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333306"),
                CarteiraModeloId = carteiraMedioPrazoModerada.Id,
                ClasseAtivo = ClasseAtivo.PreFixado,
                Percentual = 10m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333307"),
                CarteiraModeloId = carteiraMedioPrazoModerada.Id,
                ClasseAtivo = ClasseAtivo.AcoesBrasil,
                Percentual = 15m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333308"),
                CarteiraModeloId = carteiraMedioPrazoModerada.Id,
                ClasseAtivo = ClasseAtivo.FundosImobiliarios,
                Percentual = 5m
            },

            // Aposentadoria de longo prazo agressiva (8+ anos)
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333309"),
                CarteiraModeloId = carteiraLongoPrazoAgressiva.Id,
                ClasseAtivo = ClasseAtivo.AcoesBrasil,
                Percentual = 40m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333310"),
                CarteiraModeloId = carteiraLongoPrazoAgressiva.Id,
                ClasseAtivo = ClasseAtivo.AcoesExterior,
                Percentual = 25m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333311"),
                CarteiraModeloId = carteiraLongoPrazoAgressiva.Id,
                ClasseAtivo = ClasseAtivo.FundosImobiliarios,
                Percentual = 15m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333312"),
                CarteiraModeloId = carteiraLongoPrazoAgressiva.Id,
                ClasseAtivo = ClasseAtivo.IPCA,
                Percentual = 15m
            },
            new CarteiraModeloClasse
            {
                Id = Guid.Parse("33333333-3333-3333-3333-333333333313"),
                CarteiraModeloId = carteiraLongoPrazoAgressiva.Id,
                ClasseAtivo = ClasseAtivo.PosFixadoCDI,
                Percentual = 5m
            }
        );
    }
}
