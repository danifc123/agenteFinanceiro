"""Configurações da aplicação, lidas de variáveis de ambiente (ou do arquivo de ambiente local)."""

from functools import lru_cache

from cryptography.fernet import Fernet
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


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
    root_initial_password: str = "Root@123"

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
