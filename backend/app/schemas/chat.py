"""Schemas do chat com o assistente."""

import uuid
from datetime import date
from typing import Annotated

from pydantic import ConfigDict, StringConstraints

from app.models.enums import ObjetivoInvestimento, PapelChat, PerfilRisco
from app.schemas.base import DataHora, Decimal2, SchemaBase

TAMANHO_MAXIMO_PERGUNTA = 2000

Pergunta = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=TAMANHO_MAXIMO_PERGUNTA)
]


class PerguntaRequest(SchemaBase):
    # O texto do usuário não deve ecoar nas mensagens de erro de validação.
    model_config = ConfigDict(hide_input_in_errors=True)

    pergunta: Pergunta


class PeriodoResponse(SchemaBase):
    """Janela dos lançamentos detalhados que o assistente efetivamente recebeu."""

    descricao: str
    fim: date
    inicio: date
    truncado: bool


class PropostaPlanoResponse(SchemaBase):
    """Proposta de plano do assistente: dado para o usuário revisar; nada é salvo por ela."""

    aporte_mensal: Decimal2
    nome: str
    objetivo: ObjetivoInvestimento
    perfil_risco: PerfilRisco
    prazo_anos: int
    taxa_anual: Decimal2
    valor_inicial: Decimal2


class FonteWebResponse(SchemaBase):
    """Página consultada pela pesquisa na internet (só http ou https)."""

    titulo: str
    url: str


class RespostaChatResponse(SchemaBase):
    # Nulo na pesquisa na internet: nenhum lançamento do usuário foi usado.
    periodo: PeriodoResponse | None
    # Fontes da pesquisa; nulo quando a pergunta não foi uma pesquisa.
    fontes: list[FonteWebResponse] | None = None
    pesquisa_na_internet: bool = False
    # Consulta feita na internet, mostrada ao usuário; nulo quando não houve pesquisa.
    consulta_pesquisada: str | None = None
    # HTML das sugestões de busca do Google, para exibir em quadro isolado, nunca na página.
    sugestoes_busca: str | None = None
    # Nula: sem proposta, proposta inválida ou resposta bloqueada pela verificação.
    proposta_plano: PropostaPlanoResponse | None = None
    resposta: str
    # False quando os números não puderam ser confirmados e a resposta foi substituída.
    verificada: bool


class MensagemChatResponse(SchemaBase):
    conteudo: str
    criado_em: DataHora
    id: uuid.UUID
    papel: PapelChat
