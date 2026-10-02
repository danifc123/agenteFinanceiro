"""Configurações da aplicação, lidas de variáveis de ambiente (ou do arquivo de ambiente local)."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    cors_origins: list[str] = ["http://localhost:4200"]
    database_url: str
    jwt_audience: str = "FinanceControl"
    jwt_expiration_minutes: int = 60
    jwt_issuer: str = "FinanceControl"
    jwt_key: str = Field(min_length=32)
    # Senha do usuário Root na primeira criação (altere em produção).
    root_initial_password: str = "Root@123"


@lru_cache
def get_settings() -> Settings:
    """Retorna as configurações da aplicação (carregadas uma única vez)."""
    return Settings()  # type: ignore[call-arg]
