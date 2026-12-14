"""Configurações da aplicação, lidas de variáveis de ambiente (ou do arquivo de ambiente local)."""

from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from cryptography.fernet import Fernet
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SENHA_ROOT_PADRAO = "Root@123"
_ESQUEMAS_POSTGRES = ("postgres://", "postgresql://")
_DRIVER_ASSINCRONO = "postgresql+asyncpg://"


def normalizar_url_banco(url: str) -> str:
    """Converte a URL de banco no formato dos provedores para o driver assíncrono (asyncpg).

    Provedores como Neon e Render entregam `postgresql://...?sslmode=require`. O asyncpg não
    entende `sslmode` (usa `ssl`) nem `channel_binding`. URLs SQLite ou já no formato
    `postgresql+asyncpg://` seguem como estão.
    """
    esquema = next((e for e in _ESQUEMAS_POSTGRES if url.startswith(e)), None)
    if esquema is None and not url.startswith(_DRIVER_ASSINCRONO):
        return url
    if esquema is not None:
        url = _DRIVER_ASSINCRONO + url[len(esquema) :]
    partes = urlsplit(url)
    parametros = [
        ("ssl" if chave == "sslmode" else chave, valor)
        for chave, valor in parse_qsl(partes.query, keep_blank_values=True)
        if chave != "channel_binding"
    ]
    return urlunsplit(partes._replace(query=urlencode(parametros, safe="-_.")))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    cors_origins: list[str] = ["http://localhost:4200"]
    database_url: str
    jwt_audience: str = "FinanceControl"
    jwt_expiration_minutes: int = 60
    jwt_issuer: str = "FinanceControl"
    # Chaves Fernet (separadas por vírgula) que protegem as chaves de API de IA dos usuários. A
    # primeira cifra; todas decifram (permite rotação). `repr=False` evita vazá-las em logs.
    ia_chaves_criptografia: str = Field(default="", repr=False)
    jwt_key: str = Field(min_length=32)
    # Senha do usuário Root na primeira criação (altere em produção).
    root_initial_password: str = SENHA_ROOT_PADRAO

    @field_validator("database_url", mode="before")
    @classmethod
    def _normalizar_database_url(cls, valor: object) -> object:
        return normalizar_url_banco(valor) if isinstance(valor, str) else valor

    @property
    def ia_chaves(self) -> list[str]:
        """Chaves de criptografia da IA, na ordem configurada, sem espaços nem itens vazios."""
        return [chave.strip() for chave in self.ia_chaves_criptografia.split(",") if chave.strip()]

    @property
    def ia_habilitada(self) -> bool:
        """Verdadeiro só se há ao menos uma chave e todas são chaves Fernet válidas."""
        chaves = self.ia_chaves
        return bool(chaves) and all(_chave_fernet_valida(chave) for chave in chaves)


def _chave_fernet_valida(chave: str) -> bool:
    """Indica se `chave` é uma chave Fernet (32 bytes em base64 url-safe)."""
    try:
        Fernet(chave)
    except ValueError:
        return False
    return True


@lru_cache
def get_settings() -> Settings:
    """Retorna as configurações da aplicação (carregadas uma única vez)."""
    return Settings()  # type: ignore[call-arg]
