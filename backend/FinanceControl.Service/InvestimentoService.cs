using FinanceControl.Model;
using FinanceControl.ModelEF;
using FinanceControl.Service.DTOs;
using Microsoft.EntityFrameworkCore;

namespace FinanceControl.Service;

public class InvestimentoService : IInvestimentoService
{
    private readonly FinanceControlDbContext _db;

    public InvestimentoService(FinanceControlDbContext db)
    {
        _db = db;
    }

    public async Task<RecomendacaoInvestimentoResponse?> GerarRecomendacaoAsync(
        Guid usuarioId,
        RecomendacaoInvestimentoRequest request,
        CancellationToken ct = default)
    {
        // usuarioId reservado para futuras personalizações (carteiras por usuário).

        if (request.PrazoAnos < 1 || (request.ValorInicial <= 0 && request.AporteMensal <= 0))
        {
            return null;
        }

        var query = _db.CarteirasModelo
            .Include(c => c.Classes)
            .Where(c => c.PerfilRisco == request.PerfilRisco
                        && c.Objetivo == request.Objetivo
                        && c.PrazoMinAnos <= request.PrazoAnos);

        query = query.Where(c => c.PrazoMaxAnos == null || c.PrazoMaxAnos >= request.PrazoAnos);

        var carteira = await query
            .OrderBy(c => c.PrazoMinAnos)
            .ThenBy(c => c.PrazoMaxAnos ?? int.MaxValue)
            .FirstOrDefaultAsync(ct);

        if (carteira is null)
        {
            return null;
        }

        var alocacoes = carteira.Classes
            .OrderBy(c => c.ClasseAtivo)
            .Select(c => new CarteiraClasseResponse(
                c.ClasseAtivo,
                c.Percentual,
                DescreverClasseAtivo(c.ClasseAtivo)))
            .ToArray();

        var resumo = GerarResumoTexto(carteira, request, alocacoes);

        return new RecomendacaoInvestimentoResponse(
            carteira.Nome,
            carteira.Descricao,
            carteira.PerfilRisco,
            carteira.Objetivo,
            carteira.PrazoMinAnos,
            carteira.PrazoMaxAnos,
            alocacoes,
            resumo);
    }

    private static string DescreverClasseAtivo(ClasseAtivo classe)
    {
        return classe switch
        {
            ClasseAtivo.Caixa =>
                "Caixa / reserva imediata para gastos de curtíssimo prazo.",
            ClasseAtivo.PosFixadoCDI =>
                "Renda fixa pós-fixada atrelada ao CDI (CDBs, fundos DI, etc.).",
            ClasseAtivo.PosFixadoSelic =>
                "Renda fixa pós-fixada atrelada à taxa Selic (Tesouro Selic, CDBs Selic).",
            ClasseAtivo.IPCA =>
                "Títulos atrelados à inflação (Tesouro IPCA+, debêntures incentivadas, etc.) para proteger o poder de compra.",
            ClasseAtivo.PreFixado =>
                "Títulos de renda fixa prefixados, que travam uma taxa de juros nominal até o vencimento.",
            ClasseAtivo.AcoesBrasil =>
                "Exposição à renda variável em ações brasileiras (ETFs, fundos de ações, carteira diversificada).",
            ClasseAtivo.AcoesExterior =>
                "Exposição à renda variável no exterior (ETFs internacionais, BDRs, fundos globais).",
            ClasseAtivo.FundosImobiliarios =>
                "Fundos imobiliários listados em bolsa, que investem em imóveis ou recebíveis imobiliários.",
            _ => "Classe de ativo não especificada."
        };
    }

    private static string GerarResumoTexto(
        CarteiraModelo carteira,
        RecomendacaoInvestimentoRequest request,
        IReadOnlyCollection<CarteiraClasseResponse> alocacoes)
    {
        var perfil = carteira.PerfilRisco.ToString();
        var objetivo = carteira.Objetivo switch
        {
            ObjetivoInvestimento.ReservaEmergencia => "reserva de emergência",
            ObjetivoInvestimento.MedioPrazo => "objetivo de médio prazo",
            ObjetivoInvestimento.AposentadoriaLongoPrazo => "objetivo de longo prazo / aposentadoria",
            _ => "objetivo financeiro"
        };

        var prazoParte = carteira.PrazoMaxAnos is null
            ? $"prazo a partir de {carteira.PrazoMinAnos} anos"
            : $"prazo entre {carteira.PrazoMinAnos} e {carteira.PrazoMaxAnos} anos";

        var principaisClasses = string.Join(
            ", ",
            alocacoes
                .OrderByDescending(a => a.Percentual)
                .Take(3)
                .Select(a => $"{a.Percentual:0.#}% em {a.ClasseAtivo}"));

        return
            $"Com base no seu perfil de risco {perfil} e no objetivo de {objetivo} em aproximadamente {request.PrazoAnos} anos, " +
            $"esta carteira modelo é pensada para {prazoParte}, distribuindo os recursos em {principaisClasses}. " +
            "Os percentuais são apenas uma referência educativa e não substituem uma análise individualizada ou recomendação profissional.";
    }
}

