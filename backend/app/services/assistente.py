"""Chat com o assistente: orquestra contexto, provedor, verificação de valores e histórico."""

import asyncio
import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from app.exceptions import ErroDominio, ErroNegocio, ProvedorIndisponivel
from app.ia.contexto import PeriodoConsiderado
from app.ia.criptografia import CofreDeChaves
from app.ia.fabrica import FabricaDeProvedor
from app.ia.limite import LimitadorDeUso
from app.ia.periodo import MesCitado, detectar_mes
from app.ia.persona import montar_sistema
from app.ia.proposta import PropostaPlano, extrair_proposta
from app.ia.provedor import MensagemIA, ProvedorIA
from app.ia.verificacao import mensagem_de_divergencia, verificar_valores
from app.models import MensagemChat
from app.models.enums import PapelChat
from app.repositories.configuracao_ia import ConfiguracaoIARepository
from app.repositories.mensagem_chat import MensagemChatRepository
from app.services.contexto_assistente import ContextoService

# Prazo total, em segundos, da chamada ao provedor (spec: no máximo 30 segundos).
PRAZO_CHAT_SEGUNDOS: float = 30
# Mensagens anteriores enviadas ao provedor além do contexto (decisão de design D6).
MENSAGENS_DE_HISTORICO = 10
_AVISO_PROPOSTA_INVALIDA = (
    "Não consegui montar uma proposta de plano válida. Se quiser, peça de novo informando "
    "objetivo, prazo, aporte e perfil de risco."
)
_TEXTO_DA_PROPOSTA = "Preparei uma proposta de plano para você revisar."
_SEM_PROVEDOR = (
    "É preciso cadastrar um provedor de IA antes de usar o chat. Cadastre-o na configuração de IA."
)


@dataclass(frozen=True)
class RespostaDoChat:
    periodo: PeriodoConsiderado
    texto: str
    verificada: bool
    proposta: PropostaPlano | None = None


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
    ) -> None:
        self._configuracoes = configuracoes
        self._cofre = cofre
        self._contexto = contexto
        self._fabrica = fabrica
        self._hoje = hoje
        self._limitador = limitador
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
        self._limitador.registrar(usuario_id)
        mes = detectar_mes(pergunta, self._hoje)
        contexto = await self._contexto.montar(usuario_id, mes)
        historico = await self._mensagens.ultimas(usuario_id, MENSAGENS_DE_HISTORICO)
        provedor = self._fabrica(
            configuracao, self._cofre.decifrar(configuracao.chave_criptografada)
        )
        bruta = await self._completar(
            provedor,
            sistema=montar_sistema(contexto.json),
            mensagens=[*janela_de_historico(historico), MensagemIA("user", pergunta)],
        )
        extraida = extrair_proposta(bruta)
        texto = extraida.texto
        if extraida.proposta is not None and not texto.strip():
            texto = _TEXTO_DA_PROPOSTA
        verificada = verificar_valores(texto, pergunta, contexto.valores)
        if verificada.aprovado:
            exibida = verificada.texto.strip()
            if extraida.descartada:
                exibida = f"{exibida}\n\n{_AVISO_PROPOSTA_INVALIDA}"
        else:
            referencias = _chaves_de_referencia(self._hoje, mes)
            exibida = mensagem_de_divergencia(verificada, contexto.valores, referencias)
        exibida = f"{exibida}\n\nPeríodo considerado: {contexto.periodo.descricao}."
        await self._mensagens.adicionar_par(usuario_id, pergunta, exibida)
        proposta = extraida.proposta if verificada.aprovado else None
        return RespostaDoChat(contexto.periodo, exibida, verificada.aprovado, proposta)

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
