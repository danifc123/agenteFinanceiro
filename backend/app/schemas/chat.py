"""Schemas do chat com o assistente."""

import uuid
from datetime import date
from typing import Annotated

from pydantic import ConfigDict, StringConstraints

from app.models.enums import PapelChat
from app.schemas.base import DataHora, SchemaBase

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


class RespostaChatResponse(SchemaBase):
    periodo: PeriodoResponse
    resposta: str
    # False quando os números não puderam ser confirmados e a resposta foi substituída.
    verificada: bool


class MensagemChatResponse(SchemaBase):
    conteudo: str
    criado_em: DataHora
    id: uuid.UUID
    papel: PapelChat
