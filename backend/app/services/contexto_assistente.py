"""Consulta os dados do próprio usuário e monta o contexto do chat (D2)."""

import uuid
from calendar import monthrange
from collections.abc import Sequence
from datetime import UTC, date, datetime, time

from app.ia.contexto import (
    LIMITE_LANCAMENTOS,
    MESES_DO_DETALHE_PADRAO,
    MESES_DO_RESUMO,
    ContextoChat,
    LancamentoDoContexto,
    MetaDoContexto,
    Natureza,
    PeriodoConsiderado,
    descrever_janela,
    descrever_mes,
    montar_contexto,
)
from app.ia.periodo import MesCitado
from app.models import Despesa, Receita
from app.models.lancamento import Lancamento
from app.repositories.financeiro import LancamentoRepository
from app.repositories.investimento import PlanoInvestimentoRepository
from app.repositories.meta import MetaRepository
from app.schemas.financeiro import ResumoMensalResponse
from app.services.financeiro import DashboardService, subtrair_meses
from app.services.meta import calcular_idade


def _janela(hoje: date, mes: MesCitado | None) -> tuple[date, date, str]:
    """(início, fim, descrição) da janela pedida: o mês citado ou os últimos 3 meses."""
    if mes is not None:
        ultimo_dia = monthrange(mes.ano, mes.mes)[1]
        return date(mes.ano, mes.mes, 1), date(mes.ano, mes.mes, ultimo_dia), descrever_mes(*mes)
    inicio = subtrair_meses(hoje, MESES_DO_DETALHE_PADRAO)
    return (
        inicio,
        hoje,
        f"últimos {MESES_DO_DETALHE_PADRAO} meses ({descrever_janela(inicio, hoje)})",
    )


def _em_utc(dia: date, hora: time) -> datetime:
    return datetime.combine(dia, hora, tzinfo=UTC)


def _convertido(lancamento: Lancamento, natureza: Natureza) -> LancamentoDoContexto:
    return LancamentoDoContexto(
        categoria=lancamento.categoria_nome,
        data=lancamento.data.date(),
        descricao=lancamento.descricao,
        natureza=natureza,
        tipo=lancamento.tipo,
        valor=lancamento.valor,
    )


class ContextoService:
    """Só lê, e só dados do `usuario_id` informado; `hoje` é injetado para ser determinístico."""

    def __init__(
        self,
        receitas: LancamentoRepository[Receita],
        despesas: LancamentoRepository[Despesa],
        planos: PlanoInvestimentoRepository,
        metas: MetaRepository,
        hoje: date,
    ) -> None:
        self._despesas = despesas
        self._hoje = hoje
        self._metas = metas
        self._planos = planos
        self._receitas = receitas

    async def montar(self, usuario_id: uuid.UUID, mes: MesCitado | None = None) -> ContextoChat:
        """Resumo de 12 meses + lançamentos do período (até 500) + planos + meta."""
        inicio, fim, descricao = _janela(self._hoje, mes)
        lancamentos, truncado = await self._lancamentos(usuario_id, inicio, fim)
        periodo = self._periodo(inicio, fim, descricao, lancamentos, truncado)
        meta = await self._metas.obter_por_usuario(usuario_id)
        return montar_contexto(
            hoje=self._hoje,
            resumo=await self._resumo(usuario_id, inicio),
            lancamentos=lancamentos,
            periodo=periodo,
            planos=await self._planos.listar_por_usuario(usuario_id),
            meta=None
            if meta is None
            else MetaDoContexto(
                idade_atual=calcular_idade(meta.data_nascimento, self._hoje),
                idade_desejada=meta.idade_desejada,
                renda_mensal_desejada=meta.renda_mensal_desejada,
            ),
        )

    async def _lancamentos(
        self, usuario_id: uuid.UUID, inicio: date, fim: date
    ) -> tuple[Sequence[LancamentoDoContexto], bool]:
        """Os mais recentes das duas tabelas (máx. 500); o 501º só indica que houve corte."""
        desde, ate = _em_utc(inicio, time.min), _em_utc(fim, time.max)
        limite = LIMITE_LANCAMENTOS + 1
        receitas = await self._receitas.listar_por_usuario(usuario_id, desde, ate, limite)
        despesas = await self._despesas.listar_por_usuario(usuario_id, desde, ate, limite)
        juntos = [(r, Natureza.RECEITA) for r in receitas] + [
            (d, Natureza.DESPESA) for d in despesas
        ]
        juntos.sort(key=lambda par: (par[0].data, str(par[0].id)), reverse=True)
        escolhidos = juntos[:LIMITE_LANCAMENTOS]
        return [_convertido(item, natureza) for item, natureza in escolhidos], len(juntos) > len(
            escolhidos
        )

    def _periodo(
        self,
        inicio: date,
        fim: date,
        descricao: str,
        lancamentos: Sequence[LancamentoDoContexto],
        truncado: bool,
    ) -> PeriodoConsiderado:
        if not truncado:
            return PeriodoConsiderado(descricao, fim, inicio, truncado=False)
        mais_antigo, mais_recente = lancamentos[-1].data, lancamentos[0].data
        texto = (
            f"os {LIMITE_LANCAMENTOS} lançamentos mais recentes, "
            f"{descrever_janela(mais_antigo, mais_recente)} "
            f"(há lançamentos mais antigos no período pedido: {descricao})"
        )
        return PeriodoConsiderado(texto, mais_recente, mais_antigo, truncado=True)

    async def _resumo(
        self, usuario_id: uuid.UUID, inicio_detalhe: date
    ) -> list[ResumoMensalResponse]:
        """Resumo mensal dos últimos 12 meses (meses inteiros), ampliado até o mês citado."""
        primeiro_do_mes = self._hoje.replace(day=1)
        meses_ate_o_periodo = (
            (primeiro_do_mes.year - inicio_detalhe.year) * 12
            + primeiro_do_mes.month
            - inicio_detalhe.month
        )
        painel = DashboardService(self._receitas, self._despesas)
        return await painel.resumo_mensal(
            usuario_id, max(MESES_DO_RESUMO, meses_ate_o_periodo), primeiro_do_mes
        )
