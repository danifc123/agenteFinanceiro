"""Schemas do provedor de IA do usuário. A chave de API só entra; nunca sai."""

from typing import Annotated, Self

from pydantic import (
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.ia.adaptadores.google import nome_de_modelo_valido
from app.models.enums import TipoProvedorIA
from app.schemas.base import DataHora, SchemaBase

_TAMANHO_MAXIMO_CHAVE = 500
_TAMANHO_MAXIMO_MODELO = 200
_TAMANHO_MAXIMO_ENDERECO = 2000

TextoObrigatorio = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ConfiguracaoIARequest(SchemaBase):
    """Cadastro ou substituição da configuração de IA.

    `hide_input_in_errors` evita que o texto de um erro de validação ecoe o corpo da requisição,
    que contém a chave de API. Endereço seguro (HTTPS, rede pública) é checado no service, pois
    exige consulta de DNS.
    """

    model_config = ConfigDict(hide_input_in_errors=True)

    chave_api: SecretStr = Field(min_length=1, max_length=_TAMANHO_MAXIMO_CHAVE)
    consentimento: bool
    endereco_base: str | None = Field(default=None, max_length=_TAMANHO_MAXIMO_ENDERECO)
    modelo: TextoObrigatorio = Field(max_length=_TAMANHO_MAXIMO_MODELO)
    provedor: TipoProvedorIA

    @field_validator("chave_api")
    @classmethod
    def recusar_chave_em_branco(cls, chave: SecretStr) -> SecretStr:
        if not chave.get_secret_value().strip():
            raise ValueError("A chave de API não pode estar em branco.")
        return chave

    @model_validator(mode="after")
    def validar_regras_do_cadastro(self) -> Self:
        if not self.consentimento:
            raise ValueError(
                "É preciso confirmar o consentimento de envio dos dados ao provedor de IA "
                "(consentimento)."
            )
        if self.provedor is TipoProvedorIA.Google and not nome_de_modelo_valido(self.modelo):
            raise ValueError(
                "Nome de modelo inválido para o Google: use só letras, números, ponto, hífen e "
                "sublinhado (modelo)."
            )
        self.endereco_base = (self.endereco_base or "").strip() or None
        if self.provedor is TipoProvedorIA.Generico and self.endereco_base is None:
            raise ValueError("O endereço base é obrigatório no provedor genérico (enderecoBase).")
        if self.provedor is not TipoProvedorIA.Generico and self.endereco_base is not None:
            raise ValueError(
                "O endereço base só é aceito no provedor genérico; "
                f"o provedor {self.provedor.name} usa endereço próprio (enderecoBase)."
            )
        return self


class ConfiguracaoIAResponse(SchemaBase):
    """Configuração do usuário sem a chave: só os 4 últimos caracteres para reconhecê-la."""

    atualizado_em: DataHora
    chave_final4: str
    consentimento_em: DataHora
    endereco_base: str | None
    modelo: str
    provedor: TipoProvedorIA


class TesteChaveResponse(SchemaBase):
    """Resultado de um teste de chave bem-sucedido (falhas viram erro HTTP com `message`)."""

    mensagem: str
    sucesso: bool
