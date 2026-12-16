"""Chat com o assistente: orquestra contexto, provedor, verificação de valores e histórico."""

import asyncio
import re
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from app.exceptions import (
    ErroDominio,
    ErroNegocio,
    LimiteExcedido,
    ProvedorIndisponivel,
)
from app.ia.consulta import (
    DadosPrivados,
    coletar_dados_privados,
    consulta_e_segura,
    extrair_pedido,
    sem_pedido,
)
from app.ia.contexto import PeriodoConsiderado
from app.ia.criptografia import CofreDeChaves
from app.ia.fabrica import FabricaDeProvedor
from app.ia.limite import LimitadorDeUso
from app.ia.periodo import MesCitado, detectar_mes
from app.ia.persona import montar_sistema, montar_sistema_pesquisa
from app.ia.pesquisa import montar_rodape, remover_links
from app.ia.proposta import PropostaPlano, extrair_proposta
from app.ia.provedor import (
    FonteWeb,
    MensagemIA,
    ProvedorComPesquisa,
    ProvedorIA,
    ResultadoPesquisa,
    TextoCortado,
)
from app.ia.verificacao import mensagem_de_divergencia, verificar_valores
from app.models import MensagemChat
from app.models.enums import PapelChat
from app.repositories.configuracao_ia import ConfiguracaoIARepository
from app.repositories.mensagem_chat import MensagemChatRepository
from app.services.contexto_assistente import ContextoService

# Prazo total, em segundos, da chamada ao provedor (spec: no máximo 30 segundos).
PRAZO_CHAT_SEGUNDOS: float = 60
# A pesquisa na internet demora mais: o provedor busca e lê páginas antes de responder.
PRAZO_PESQUISA_SEGUNDOS: float = 60
PESQUISAS_POR_DIA_PADRAO = 20
# Mensagens anteriores enviadas ao provedor além do contexto (decisão de design D6).
MENSAGENS_DE_HISTORICO = 10
_AVISO_PROPOSTA_INVALIDA = (
    "Não consegui montar uma proposta de plano válida. Se quiser, peça de novo informando "
    "objetivo, prazo, aporte e perfil de risco."
)
_TEXTO_DA_PROPOSTA = "Preparei uma proposta de plano para você revisar."
_CONSULTA_RECUSADA = (
    "Eu quis pesquisar na internet, mas não consegui montar uma consulta que não repita dados "
    "seus. Pergunte de novo com termos mais gerais (por exemplo, sem nomes, valores ou "
    "descrições dos seus lançamentos)."
)
_LIMITE_DE_PESQUISAS = (
    "Você atingiu o limite de {maximo} pesquisas na internet por dia. Posso responder com o que "
    "já sei se você reformular a pergunta, ou você pode tentar de novo amanhã."
)
# A linha do período é escrita pelo sistema; o modelo tende a copiá-la do histórico.
_LINHA_DE_PERIODO = re.compile(
    r"^[ \t]*[*_]*Período considerado\b.*(?:\n|$)", re.IGNORECASE | re.MULTILINE
)
_AVISO_DE_CORTE = 'A resposta ficou longa e foi cortada. Escreva "continue" para eu terminar.'
# Numa resposta cortada, o que começou e não fechou (bloco ou marcador) não pode ser exibido.
_BLOCO_INCOMPLETO = re.compile(
    r"<(simulacao|plano|pesquisar)>(?:(?!</\1>).)*\Z|\{\{[^}]*\}?\Z|<[/a-z]*\Z",
    re.DOTALL | re.IGNORECASE,
)
_SEM_PROVEDOR = (
    "É preciso cadastrar um provedor de IA antes de usar o chat. Cadastre-o na configuração de IA."
)


@dataclass(frozen=True)
class RespostaDoChat:
    # Nulo na pesquisa na internet: nenhum lançamento do usuário foi usado.
    periodo: PeriodoConsiderado | None
    texto: str
    verificada: bool
    proposta: PropostaPlano | None = None
    pesquisou: bool = False
    consulta: str | None = None
    fontes: tuple[FonteWeb, ...] | None = None
    sugestoes_html: str | None = None


def janela_de_historico(historico: Sequence[MensagemChat]) -> list[MensagemIA]:
    """Mensagens anteriores prontas para o provedor: alternadas, começando e terminando certo.

    Começa por mensagem de usuário e termina em resposta do assistente, para a pergunta nova
    fechar a alternância (a Anthropic recusa papéis repetidos). Papéis repetidos mantêm o mais
    recente; sobras no começo (ex.: pergunta apagada pela retenção) são descartadas.
    """
    alternadas: list[MensagemIA] = []
    for mensagem in historico:
        papel = "user" if mensagem.papel is PapelChat.Usuario else "assistant"
        item = MensagemIA(papel=papel, conteudo=mensagem.conteudo)
        if alternadas and alternadas[-1].papel == papel:
            alternadas[-1] = item
        else:
            alternadas.append(item)
    while alternadas and alternadas[0].papel != "user":
        alternadas.pop(0)
    while alternadas and alternadas[-1].papel == "user":
        alternadas.pop()
    return alternadas


def _chaves_de_referencia(hoje: date, mes: MesCitado | None) -> list[str]:
    """Totais que o sistema mostra quando bloqueia uma resposta: mês corrente e mês citado."""
    meses = [(hoje.year, hoje.month)]
    if mes is not None:
        meses.append((mes.ano, mes.mes))
    chaves = [
        f"{tipo}_{ano}_{numero:02d}"
        for ano, numero in meses
        for tipo in ("receitas", "despesas", "economizado")
    ]
    return [*chaves, "total_receitas_periodo", "total_despesas_periodo"]


class AssistenteService:
    def __init__(  # noqa: PLR0913 - dependências injetadas, sem estado próprio
        self,
        configuracoes: ConfiguracaoIARepository,
        cofre: CofreDeChaves,
        fabrica: FabricaDeProvedor,
        limitador: LimitadorDeUso,
        contexto: ContextoService,
        mensagens: MensagemChatRepository,
        hoje: date,
        prazo_segundos: float = PRAZO_CHAT_SEGUNDOS,
        limitador_pesquisa: LimitadorDeUso | None = None,
        maximo_pesquisas_por_dia: int = PESQUISAS_POR_DIA_PADRAO,
    ) -> None:
        self._configuracoes = configuracoes
        self._cofre = cofre
        self._contexto = contexto
        self._fabrica = fabrica
        self._hoje = hoje
        self._limitador = limitador
        self._limitador_pesquisa = limitador_pesquisa or LimitadorDeUso(
            maximo=maximo_pesquisas_por_dia, janela_segundos=24 * 60 * 60
        )
        self._mensagens = mensagens
        self._prazo = prazo_segundos

    async def perguntar(self, usuario_id: uuid.UUID, pergunta: str) -> RespostaDoChat:
        """Responde a pergunta do próprio usuário.

        Levanta ErroNegocio (sem provedor), LimiteExcedido (10 por minuto; o provedor não é
        chamado), ChaveRecusada, LimiteDoProvedor ou ProvedorIndisponivel (inclui passar do prazo
        e resposta vazia). Só grava o histórico se houver resposta exibível; grava o que foi
        exibido, nunca a saída crua do modelo.
        """
        configuracao = await self._configuracoes.obter_por_usuario(usuario_id)
        if configuracao is None:
            raise ErroNegocio(_SEM_PROVEDOR)
        provedor = self._fabrica(
            configuracao, self._cofre.decifrar(configuracao.chave_criptografada)
        )
        self._limitador.registrar(usuario_id)
        mes = detectar_mes(pergunta, self._hoje)
        contexto = await self._contexto.montar(usuario_id, mes)
        historico = await self._mensagens.ultimas(usuario_id, MENSAGENS_DE_HISTORICO)
        com_busca = isinstance(provedor, ProvedorComPesquisa)
        bruta = await self._completar(
            provedor,
            sistema=montar_sistema(contexto.json, com_pesquisa=com_busca),
            mensagens=[*janela_de_historico(historico), MensagemIA("user", pergunta)],
        )
        cortada = isinstance(bruta, TextoCortado)
        if cortada:
            bruta = _BLOCO_INCOMPLETO.sub("", bruta).strip() or _AVISO_DE_CORTE
        pedido = extrair_pedido(bruta)
        if pedido is not None and isinstance(provedor, ProvedorComPesquisa):
            dados = coletar_dados_privados(contexto.json)
            return await self._atender_pedido(
                usuario_id, pergunta, provedor, pedido.consulta, dados
            )
        if pedido is not None:
            # Provedor sem busca: o marcador não vale nada e sai do texto.
            bruta = sem_pedido(bruta)
            if not bruta.strip():
                raise ProvedorIndisponivel
        extraida = extrair_proposta(bruta)
        texto = extraida.texto
        if extraida.proposta is not None and not texto.strip():
            texto = _TEXTO_DA_PROPOSTA
        verificada = verificar_valores(texto, pergunta, contexto.valores)
        if verificada.aprovado:
            exibida = _LINHA_DE_PERIODO.sub("", verificada.texto).strip()
            if extraida.descartada:
                exibida = f"{exibida}\n\n{_AVISO_PROPOSTA_INVALIDA}"
            if cortada and exibida != _AVISO_DE_CORTE:
                exibida = f"{exibida}\n\n{_AVISO_DE_CORTE}"
        else:
            referencias = _chaves_de_referencia(self._hoje, mes)
            exibida = mensagem_de_divergencia(verificada, contexto.valores, referencias)
        exibida = f"{exibida}\n\nPeríodo considerado: {contexto.periodo.descricao}."
        await self._mensagens.adicionar_par(usuario_id, pergunta, exibida)
        proposta = extraida.proposta if verificada.aprovado else None
        return RespostaDoChat(contexto.periodo, exibida, verificada.aprovado, proposta)

    async def _atender_pedido(
        self,
        usuario_id: uuid.UUID,
        pergunta: str,
        provedor: ProvedorComPesquisa,
        consulta: str | None,
        dados: DadosPrivados,
    ) -> RespostaDoChat:
        """O modelo pediu uma busca: valida a consulta e pesquisa sem dados do usuário.

        A busca recebe só a consulta (sem dados, sem histórico). Consulta fora do formato ou que
        repete dado do usuário não é pesquisada. A verificação de valores não se aplica: os números
        vêm da internet e a resposta leva o aviso, a data e as fontes. Links do modelo saem.
        """
        if consulta is None or not consulta_e_segura(consulta, dados):
            return await self._responder_sem_busca(usuario_id, pergunta, _CONSULTA_RECUSADA)
        try:
            self._limitador_pesquisa.registrar(usuario_id)
        except LimiteExcedido:
            mensagem = _LIMITE_DE_PESQUISAS.format(maximo=self._limitador_pesquisa.maximo)
            return await self._responder_sem_busca(usuario_id, pergunta, mensagem)
        resultado = await self._buscar(provedor, consulta)
        texto = remover_links(extrair_proposta(resultado.texto).texto)
        if not texto:
            raise ProvedorIndisponivel
        if isinstance(resultado.texto, TextoCortado):
            texto = f"{texto}\n\n{_AVISO_DE_CORTE}"
        rodape = montar_rodape(self._hoje, resultado.fontes)
        exibida = f"Pesquisei: «{consulta}»\n\n{texto}\n\n{rodape}"
        await self._mensagens.adicionar_par(usuario_id, pergunta, exibida)
        return RespostaDoChat(
            periodo=None,
            texto=exibida,
            verificada=True,
            pesquisou=True,
            consulta=consulta,
            fontes=resultado.fontes,
            sugestoes_html=resultado.sugestoes_html,
        )

    async def _responder_sem_busca(
        self, usuario_id: uuid.UUID, pergunta: str, mensagem: str
    ) -> RespostaDoChat:
        await self._mensagens.adicionar_par(usuario_id, pergunta, mensagem)
        return RespostaDoChat(periodo=None, texto=mensagem, verificada=True)

    async def _buscar(self, provedor: ProvedorComPesquisa, pergunta: str) -> ResultadoPesquisa:
        try:
            async with asyncio.timeout(PRAZO_PESQUISA_SEGUNDOS):
                return await provedor.pesquisar(
                    sistema=montar_sistema_pesquisa(), pergunta=pergunta
                )
        except ErroDominio:
            raise
        except Exception:
            # Mesma razão de `_completar`: a causa pode conter a chave e é descartada.
            raise ProvedorIndisponivel from None

    async def _completar(
        self, provedor: ProvedorIA, *, sistema: str, mensagens: list[MensagemIA]
    ) -> str:
        """Chama o provedor com prazo total; qualquer falha inesperada vira erro genérico."""
        try:
            async with asyncio.timeout(self._prazo):
                texto = await provedor.completar(sistema=sistema, mensagens=mensagens)
        except ErroDominio:
            raise
        except Exception:
            # Fronteira de I/O: o texto de um erro do adaptador pode conter a chave (URL,
            # cabeçalho). A causa é descartada de propósito.
            raise ProvedorIndisponivel from None
        if not texto.strip():
            raise ProvedorIndisponivel
        return texto
