"""Regras de negócio de investimento: recomendação de carteira e planos."""

import uuid
from collections.abc import Sequence
from decimal import Decimal

from app.exceptions import ErroNegocio, NaoEncontrado
from app.models import CarteiraModelo, PlanoInvestimento
from app.models.enums import ClasseAtivo, ObjetivoInvestimento
from app.repositories.investimento import CarteiraModeloRepository, PlanoInvestimentoRepository
from app.schemas.investimento import (
    CarteiraClasseResponse,
    PlanoInvestimentoCreateRequest,
    RecomendacaoRequest,
    RecomendacaoResponse,
)

_DESCRICAO_CLASSE = {
    ClasseAtivo.AcoesBrasil: (
        "Exposição à renda variável em ações brasileiras "
        "(ETFs, fundos de ações, carteira diversificada)."
    ),
    ClasseAtivo.AcoesExterior: (
        "Exposição à renda variável no exterior (ETFs internacionais, BDRs, fundos globais)."
    ),
    ClasseAtivo.Caixa: "Caixa / reserva imediata para gastos de curtíssimo prazo.",
    ClasseAtivo.FundosImobiliarios: (
        "Fundos imobiliários listados em bolsa, que investem em imóveis ou recebíveis imobiliários."
    ),
    ClasseAtivo.IPCA: (
        "Títulos atrelados à inflação (Tesouro IPCA+, debêntures incentivadas, etc.) "
        "para proteger o poder de compra."
    ),
    ClasseAtivo.PosFixadoCDI: "Renda fixa pós-fixada atrelada ao CDI (CDBs, fundos DI, etc.).",
    ClasseAtivo.PosFixadoSelic: (
        "Renda fixa pós-fixada atrelada à taxa Selic (Tesouro Selic, CDBs Selic)."
    ),
    ClasseAtivo.PreFixado: (
        "Títulos de renda fixa prefixados, que travam uma taxa de juros nominal até o vencimento."
    ),
}

_DESCRICAO_OBJETIVO = {
    ObjetivoInvestimento.AposentadoriaLongoPrazo: "longo prazo / aposentadoria",
    ObjetivoInvestimento.MedioPrazo: "médio prazo",
    ObjetivoInvestimento.ReservaEmergencia: "reserva de emergência",
}

_MSG_PARAMETROS = (
    "Informe um prazo em anos maior ou igual a 1 "
    "e um valor inicial ou aporte mensal maior que zero."
)


class InvestimentoService:
    def __init__(self, carteiras: CarteiraModeloRepository) -> None:
        self._carteiras = carteiras

    async def recomendar(self, request: RecomendacaoRequest) -> RecomendacaoResponse:
        """Seleciona a carteira modelo compatível com perfil, objetivo e prazo informados.

        Lança ErroNegocio se os parâmetros forem inválidos e NaoEncontrado se não houver carteira.
        """
        _validar_parametros(request.prazo_anos, request.valor_inicial, request.aporte_mensal)

        carteira = await self._carteiras.obter_compativel(
            request.perfil_risco, request.objetivo, request.prazo_anos
        )
        if carteira is None:
            raise NaoEncontrado(
                "Não foi encontrada uma carteira modelo compatível com os parâmetros informados."
            )

        alocacoes = [
            CarteiraClasseResponse(
                classe_ativo=classe.classe_ativo,
                percentual=classe.percentual,
                descricao_classe=_DESCRICAO_CLASSE.get(
                    classe.classe_ativo, "Classe de ativo não especificada."
                ),
            )
            for classe in sorted(carteira.classes, key=lambda c: c.classe_ativo)
        ]
        return RecomendacaoResponse(
            alocacoes=alocacoes,
            carteira_descricao=carteira.descricao,
            carteira_nome=carteira.nome,
            objetivo=carteira.objetivo,
            perfil_risco=carteira.perfil_risco,
            prazo_sugerido_max_anos=carteira.prazo_max_anos,
            prazo_sugerido_min_anos=carteira.prazo_min_anos,
            resumo_texto=_resumir(carteira, request, alocacoes),
        )


class PlanoInvestimentoService:
    def __init__(
        self, planos: PlanoInvestimentoRepository, investimento: InvestimentoService
    ) -> None:
        self._investimento = investimento
        self._planos = planos

    async def criar(
        self, usuario_id: uuid.UUID, request: PlanoInvestimentoCreateRequest
    ) -> PlanoInvestimento:
        """Salva um plano do usuário. Nome em branco vira 'Plano de investimento'."""
        _validar_parametros(request.prazo_anos, request.valor_inicial, request.aporte_mensal)

        plano = PlanoInvestimento(
            id=uuid.uuid4(),
            aporte_mensal=request.aporte_mensal,
            nome=request.nome.strip() or "Plano de investimento",
            objetivo=request.objetivo,
            perfil_risco=request.perfil_risco,
            prazo_anos=request.prazo_anos,
            taxa_anual=request.taxa_anual,
            usuario_id=usuario_id,
            valor_inicial=request.valor_inicial,
        )
        return await self._planos.inserir(plano)

    async def listar(self, usuario_id: uuid.UUID) -> Sequence[PlanoInvestimento]:
        """Lista os planos do usuário, do mais recente ao mais antigo."""
        return await self._planos.listar_por_usuario(usuario_id)

    async def obter(self, id: uuid.UUID, usuario_id: uuid.UUID) -> PlanoInvestimento:
        """Retorna um plano do usuário; planos de terceiros são tratados como inexistentes."""
        plano = await self._planos.obter_por_id(id, usuario_id)
        if plano is None:
            raise NaoEncontrado("Plano de investimento não encontrado.")
        return plano

    async def recomendar(self, id: uuid.UUID, usuario_id: uuid.UUID) -> RecomendacaoResponse:
        """Gera a recomendação de carteira a partir dos dados de um plano salvo."""
        plano = await self.obter(id, usuario_id)
        request = RecomendacaoRequest(
            aporte_mensal=plano.aporte_mensal,
            objetivo=plano.objetivo,
            perfil_risco=plano.perfil_risco,
            prazo_anos=plano.prazo_anos,
            valor_inicial=plano.valor_inicial,
        )
        try:
            return await self._investimento.recomendar(request)
        except NaoEncontrado as erro:
            raise NaoEncontrado(
                "Não foi encontrada uma carteira modelo compatível com este plano."
            ) from erro


def _formatar_percentual(percentual: Decimal) -> str:
    return format(percentual.normalize(), "f")


def _resumir(
    carteira: CarteiraModelo,
    request: RecomendacaoRequest,
    alocacoes: list[CarteiraClasseResponse],
) -> str:
    """Monta o texto explicativo da recomendação (template determinístico)."""
    if carteira.prazo_max_anos is None:
        prazo = f"prazo a partir de {carteira.prazo_min_anos} anos"
    else:
        prazo = f"prazo entre {carteira.prazo_min_anos} e {carteira.prazo_max_anos} anos"

    principais = ", ".join(
        f"{_formatar_percentual(a.percentual)}% em {a.classe_ativo.name}"
        for a in sorted(alocacoes, key=lambda a: a.percentual, reverse=True)[:3]
    )
    objetivo = _DESCRICAO_OBJETIVO.get(carteira.objetivo, "planejamento financeiro")
    return (
        f"Com base no seu perfil de risco {carteira.perfil_risco.name} e no objetivo de "
        f"{objetivo} em aproximadamente {request.prazo_anos} anos, esta carteira modelo é "
        f"pensada para {prazo}, distribuindo os recursos em {principais}. "
        "Os percentuais são apenas uma referência educativa e não substituem uma análise "
        "individualizada ou recomendação profissional."
    )


def _validar_parametros(prazo_anos: int, valor_inicial: Decimal, aporte_mensal: Decimal) -> None:
    if prazo_anos < 1 or (valor_inicial <= 0 and aporte_mensal <= 0):
        raise ErroNegocio(_MSG_PARAMETROS)
