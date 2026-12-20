"""Importação de extrato de conta ou fatura de cartão em PDF.

Dois passos: `prever` lê o PDF e devolve as movimentações para o usuário revisar, sem gravar nada;
`confirmar` grava o que o usuário aprovou. O PDF não é guardado.
"""

import asyncio
import uuid
from collections import Counter
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, date, datetime, time
from decimal import Decimal

from app.exceptions import ErroDominio, ErroNegocio, ProvedorIndisponivel
from app.ia.criptografia import CofreDeChaves
from app.ia.extrato_ia import (
    Movimentacao,
    Origem,
    RespostaInvalida,
    interpretar,
    montar_sistema,
)
from app.ia.extrato_minimizacao import remover_identificacao
from app.ia.extrato_pdf import ler_texto
from app.ia.fabrica import FabricaDeProvedor
from app.ia.limite import LimitadorDeUso
from app.ia.provedor import MensagemIA, ProvedorIA, TextoCortado
from app.models import Categoria, Despesa, Receita
from app.models.enums import TipoCategoria
from app.repositories.categoria import CategoriaRepository
from app.repositories.configuracao_ia import ConfiguracaoIARepository
from app.repositories.financeiro import LancamentoRepository
from app.repositories.importacao import ImportacaoRepository
from app.repositories.usuario import UsuarioRepository
from app.schemas.importacao import (
    MAXIMO_DE_ITENS,
    ConfirmacaoResponse,
    ItemConfirmadoRequest,
    ItemDaPreviaResponse,
    PreviaResponse,
)

PRAZO_SEGUNDOS: float = 120
_SEM_CONSENTIMENTO = "Autorize o envio das movimentações ao provedor de IA para ler o PDF."
_SEM_PROVEDOR = (
    "É preciso cadastrar um provedor de IA antes de importar um extrato. "
    "Cadastre-o na configuração de IA."
)
_GRANDE_DEMAIS = {
    Origem.Conta: (
        "Esse extrato tem movimentações demais para ler de uma vez. Baixe um período menor no "
        "banco, por exemplo 15 dias, e envie de novo."
    ),
    Origem.Cartao: (
        "Essa fatura tem lançamentos demais para eu ler de uma vez. Por enquanto, uma fatura "
        "desse tamanho precisa ser cadastrada à mão."
    ),
}
_NADA_ENCONTRADO = (
    "Não encontrei movimentações nesse PDF. Confira se é o extrato da conta ou a fatura do cartão."
)
_FORMATO_INVALIDO = "A IA não conseguiu organizar esse PDF agora. Tente de novo em instantes."
_TIPO_DA_CATEGORIA = {"despesa": TipoCategoria.Despesa, "receita": TipoCategoria.Receita}


class ImportacaoService:
    def __init__(  # noqa: PLR0913 - dependências injetadas, sem estado próprio
        self,
        configuracoes: ConfiguracaoIARepository,
        cofre: CofreDeChaves,
        fabrica: FabricaDeProvedor,
        limitador: LimitadorDeUso,
        usuarios: UsuarioRepository,
        categorias: CategoriaRepository,
        receitas: LancamentoRepository[Receita],
        despesas: LancamentoRepository[Despesa],
        gravacao: ImportacaoRepository,
        hoje: date,
    ) -> None:
        self._categorias = categorias
        self._cofre = cofre
        self._configuracoes = configuracoes
        self._despesas = despesas
        self._fabrica = fabrica
        self._gravacao = gravacao
        self._hoje = hoje
        self._limitador = limitador
        self._receitas = receitas
        self._usuarios = usuarios

    async def prever(
        self,
        usuario_id: uuid.UUID,
        origem: Origem,
        consentimento: bool,
        ler_arquivo: Callable[[], Awaitable[bytes]],
    ) -> PreviaResponse:
        """Lê o PDF e devolve as movimentações encontradas. Não grava nada.

        O arquivo só é lido depois de conferidos o consentimento, o provedor e o limite diário.
        """
        if not consentimento:
            raise ErroNegocio(_SEM_CONSENTIMENTO)
        configuracao = await self._configuracoes.obter_por_usuario(usuario_id)
        if configuracao is None:
            raise ErroNegocio(_SEM_PROVEDOR)
        provedor = self._fabrica(
            configuracao, self._cofre.decifrar(configuracao.chave_criptografada)
        )
        self._limitador.registrar(usuario_id)
        bruto = await asyncio.to_thread(ler_texto, await ler_arquivo())
        usuario = await self._usuarios.obter_por_id(usuario_id)
        texto = remover_identificacao(bruto, usuario.nome if usuario else "")
        categorias = [
            *await self._categorias.listar_sistema(),
            *await self._categorias.listar_por_usuario(usuario_id),
        ]
        resposta = await self._completar(
            provedor,
            montar_sistema(
                origem,
                [c.nome for c in categorias if c.tipo is TipoCategoria.Despesa],
                [c.nome for c in categorias if c.tipo is TipoCategoria.Receita],
                self._hoje,
            ),
            texto,
        )
        if isinstance(resposta, TextoCortado):
            raise ErroNegocio(_GRANDE_DEMAIS[origem])
        try:
            movimentacoes = interpretar(resposta, texto, self._hoje)
        except RespostaInvalida:
            raise ProvedorIndisponivel(_FORMATO_INVALIDO) from None
        if not movimentacoes:
            raise ErroNegocio(_NADA_ENCONTRADO)
        if len(movimentacoes) > MAXIMO_DE_ITENS:
            raise ErroNegocio(_GRANDE_DEMAIS[origem])
        return PreviaResponse(itens=await self._montar(usuario_id, movimentacoes, categorias))

    async def confirmar(
        self, usuario_id: uuid.UUID, itens: Sequence[ItemConfirmadoRequest]
    ) -> ConfirmacaoResponse:
        """Grava os itens revisados como receitas e despesas do usuário, todos ou nenhum."""
        permitidas: dict[uuid.UUID, TipoCategoria] = {
            c.id: c.tipo
            for c in [
                *await self._categorias.listar_sistema(),
                *await self._categorias.listar_por_usuario(usuario_id),
            ]
        }
        lancamentos: list[Receita | Despesa] = []
        for item in itens:
            if item.categoria_id is not None and (
                permitidas.get(item.categoria_id) is not _TIPO_DA_CATEGORIA[item.natureza]
            ):
                raise ErroNegocio(f'Categoria inválida em "{item.descricao}".')
            modelo = Receita if item.natureza == "receita" else Despesa
            lancamentos.append(
                modelo(
                    id=uuid.uuid4(),
                    categoria_id=item.categoria_id,
                    # Meia-noite UTC: o mesmo que o formulário de lançamento grava.
                    data=datetime.combine(item.data, time.min, tzinfo=UTC),
                    descricao=item.descricao,
                    tipo=item.tipo,
                    usuario_id=usuario_id,
                    valor=item.valor,
                )
            )
        await self._gravacao.inserir_todos(lancamentos)
        receitas = sum(isinstance(lancamento, Receita) for lancamento in lancamentos)
        return ConfirmacaoResponse(receitas=receitas, despesas=len(lancamentos) - receitas)

    async def _completar(self, provedor: ProvedorIA, sistema: str, texto: str) -> str:
        try:
            async with asyncio.timeout(PRAZO_SEGUNDOS):
                return await provedor.completar(
                    sistema=sistema,
                    mensagens=[MensagemIA(papel="user", conteudo=texto)],
                    resposta_longa=True,
                )
        except ErroDominio:
            raise
        except Exception:
            # O texto de um erro do adaptador pode conter a chave ou o extrato: é descartado.
            raise ProvedorIndisponivel from None

    async def _montar(
        self,
        usuario_id: uuid.UUID,
        movimentacoes: Sequence[Movimentacao],
        categorias: Sequence[Categoria],
    ) -> list[ItemDaPreviaResponse]:
        ids = {(c.tipo, c.nome.casefold()): c.id for c in categorias}
        inicio = datetime.combine(min(m.data for m in movimentacoes), time.min, tzinfo=UTC)
        fim = datetime.combine(max(m.data for m in movimentacoes), time.max, tzinfo=UTC)
        # Contagem, não conjunto: um café já lançado não marca dois cafés iguais do extrato.
        existentes: Counter[tuple[bool, date, Decimal]] = Counter()
        for receita, repositorio in ((True, self._receitas), (False, self._despesas)):
            for lancamento in await repositorio.listar_por_usuario(usuario_id, inicio, fim):
                existentes[receita, lancamento.data.date(), lancamento.valor] += 1
        itens = []
        for m in movimentacoes:
            chave = (m.receita, m.data, m.valor)
            repetido = existentes[chave] > 0
            if repetido:
                existentes[chave] -= 1
            natureza = "receita" if m.receita else "despesa"
            itens.append(
                ItemDaPreviaResponse(
                    categoria_id=ids.get((_TIPO_DA_CATEGORIA[natureza], m.categoria.casefold())),
                    data=m.data,
                    descricao=m.descricao,
                    marcado=m.selo is None and not repetido,
                    natureza=natureza,
                    possivel_repetido=repetido,
                    selo=m.selo,
                    tipo=m.tipo,
                    valor=m.valor,
                )
            )
        return itens
