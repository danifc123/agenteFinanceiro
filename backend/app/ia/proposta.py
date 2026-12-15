"""Extração e validação da proposta de plano que o assistente anexa à resposta.

O modelo escreve no máximo um bloco `<plano>{JSON}</plano>` fora de `<simulacao>`. Esta função
tira o bloco do texto e devolve a proposta validada (ou `descartada=True` se algo estiver fora
do combinado: falha fechada). A proposta é só um dado devolvido ao usuário: nada é gravado aqui.
"""

import json
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from app.models.enums import ObjetivoInvestimento, PerfilRisco

NOME_PADRAO = "Plano do assistente"
PRAZO_MINIMO_ANOS = 1
PRAZO_MAXIMO_ANOS = 60
TAXA_MAXIMA = Decimal(30)
VALOR_MAXIMO = Decimal(10**12)
_TAMANHO_MAXIMO_NOME = 200
_DUAS_CASAS = Decimal("0.01")

_OBJETIVOS = {
    "reserva_emergencia": ObjetivoInvestimento.ReservaEmergencia,
    "medio_prazo": ObjetivoInvestimento.MedioPrazo,
    "aposentadoria": ObjetivoInvestimento.AposentadoriaLongoPrazo,
}
_PERFIS = {
    "conservador": PerfilRisco.Conservador,
    "moderado": PerfilRisco.Moderado,
    "agressivo": PerfilRisco.Agressivo,
}
_CAMPOS = frozenset(
    {"nome", "objetivo", "perfilRisco", "prazoAnos", "valorInicial", "aporteMensal", "taxaAnual"}
)
_BLOCO = re.compile(r"<plano>(.*?)</plano>", re.DOTALL | re.IGNORECASE)
_SIMULACAO = re.compile(r"<simulacao>.*?</simulacao>", re.DOTALL | re.IGNORECASE)
_ABERTURA = re.compile(r"<plano>", re.IGNORECASE)
_TAG_SOLTA = re.compile(r"</?plano>", re.IGNORECASE)
_LINHAS_EM_BRANCO = re.compile(r"\n{3,}")


@dataclass(frozen=True)
class PropostaPlano:
    aporte_mensal: Decimal
    nome: str
    objetivo: ObjetivoInvestimento
    perfil_risco: PerfilRisco
    prazo_anos: int
    taxa_anual: Decimal
    valor_inicial: Decimal


@dataclass(frozen=True)
class ResultadoProposta:
    # Havia marcação de plano, mas a proposta não é válida (ou há mais de uma).
    descartada: bool
    proposta: PropostaPlano | None
    # Resposta sem nenhum bloco de plano.
    texto: str


def _recusar_constante(_: str) -> None:
    raise ValueError("NaN e infinito não são valores válidos")


def _numero(valor: object) -> Decimal | None:
    """Número JSON (não texto, não booleano) como Decimal com duas casas."""
    if isinstance(valor, bool) or not isinstance(valor, int | float):
        return None
    try:
        decimal = Decimal(str(valor)).quantize(_DUAS_CASAS, rounding=ROUND_HALF_UP)
    except InvalidOperation:
        return None
    return decimal if decimal.is_finite() else None


def _inteiro(valor: object) -> int | None:
    if isinstance(valor, bool):
        return None
    if isinstance(valor, int):
        return valor
    if isinstance(valor, float) and valor.is_integer():
        return int(valor)
    return None


def _validar(conteudo: str) -> PropostaPlano | None:  # noqa: PLR0911 - cada saída é uma regra
    try:
        dados = json.loads(conteudo, parse_constant=_recusar_constante)
    except (ValueError, RecursionError):
        return None
    if not isinstance(dados, dict) or set(dados) != _CAMPOS:
        return None
    nome = dados["nome"]
    objetivo = _OBJETIVOS.get(dados["objetivo"]) if isinstance(dados["objetivo"], str) else None
    perfil = _PERFIS.get(dados["perfilRisco"]) if isinstance(dados["perfilRisco"], str) else None
    prazo = _inteiro(dados["prazoAnos"])
    valor_inicial = _numero(dados["valorInicial"])
    aporte = _numero(dados["aporteMensal"])
    taxa = _numero(dados["taxaAnual"])
    if not isinstance(nome, str) or len(nome) > _TAMANHO_MAXIMO_NOME:
        return None
    if objetivo is None or perfil is None or prazo is None:
        return None
    if valor_inicial is None or aporte is None or taxa is None:
        return None
    if not PRAZO_MINIMO_ANOS <= prazo <= PRAZO_MAXIMO_ANOS:
        return None
    if not Decimal(0) <= taxa <= TAXA_MAXIMA:
        return None
    if not (Decimal(0) <= valor_inicial <= VALOR_MAXIMO and Decimal(0) <= aporte <= VALOR_MAXIMO):
        return None
    if valor_inicial == 0 and aporte == 0:
        return None
    return PropostaPlano(
        aporte_mensal=aporte,
        nome=nome.strip() or NOME_PADRAO,
        objetivo=objetivo,
        perfil_risco=perfil,
        prazo_anos=prazo,
        taxa_anual=taxa,
        valor_inicial=valor_inicial,
    )


def _dentro_de_simulacao(texto: str, inicio: int) -> bool:
    return any(s.start() <= inicio < s.end() for s in _SIMULACAO.finditer(texto))


def extrair_proposta(resposta: str) -> ResultadoProposta:
    """Separa o bloco `<plano>` do texto e valida a proposta."""
    blocos = list(_BLOCO.finditer(resposta))
    em_simulacao = any(_dentro_de_simulacao(resposta, b.start()) for b in blocos)
    texto = _BLOCO.sub("", resposta)
    marcacao_solta = _TAG_SOLTA.search(texto) is not None
    if marcacao_solta:
        # Abertura sem fechamento: descarta dali até o fim, para não vazar o JSON no texto.
        abertura = _ABERTURA.search(texto)
        if abertura is not None:
            texto = texto[: abertura.start()]
        texto = _TAG_SOLTA.sub("", texto)
    texto = _LINHAS_EM_BRANCO.sub("\n\n", texto).strip()
    if not blocos and not marcacao_solta:
        return ResultadoProposta(descartada=False, proposta=None, texto=resposta)
    proposta = None
    if len(blocos) == 1 and not marcacao_solta and not em_simulacao:
        proposta = _validar(blocos[0].group(1))
    return ResultadoProposta(descartada=proposta is None, proposta=proposta, texto=texto)
