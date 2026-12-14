"""Spec prepare-deploy: URL de banco no formato do provedor e aviso da senha padrão do Root."""

import logging

import pytest

from app import main as principal
from app.config import Settings, normalizar_url_banco

_CHAVE_JWT = "chave-de-teste-com-pelo-menos-32-caracteres!"


@pytest.mark.parametrize(
    ("entrada", "esperada"),
    [
        (
            "postgresql://u:p@host/db?sslmode=require&channel_binding=require",
            "postgresql+asyncpg://u:p@host/db?ssl=require",
        ),
        ("postgres://u:p@host:5432/db", "postgresql+asyncpg://u:p@host:5432/db"),
        ("postgresql+asyncpg://u:p@host/db", "postgresql+asyncpg://u:p@host/db"),
        (
            "postgresql+asyncpg://u:p@host/db?ssl=require",
            "postgresql+asyncpg://u:p@host/db?ssl=require",
        ),
        ("sqlite+aiosqlite:///./local-dev.db", "sqlite+aiosqlite:///./local-dev.db"),
        (
            "postgresql://u:p%40x@host/db?sslmode=verify-full&application_name=fc",
            "postgresql+asyncpg://u:p%40x@host/db?ssl=verify-full&application_name=fc",
        ),
    ],
    ids=["neon", "postgres_curto", "ja_correta", "ja_com_ssl", "sqlite", "senha_com_arroba"],
)
def test_deveria_converter_url_do_provedor_para_o_driver_assincrono(
    entrada: str, esperada: str
) -> None:
    assert normalizar_url_banco(entrada) == esperada


def test_deveria_normalizar_a_url_ao_carregar_as_configuracoes() -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql://u:p@host/db?sslmode=require",
        jwt_key=_CHAVE_JWT,
    )

    assert settings.database_url == "postgresql+asyncpg://u:p@host/db?ssl=require"


def test_deveria_avisar_quando_a_senha_do_root_for_a_padrao(
    caplog: pytest.LogCaptureFixture, settings: Settings
) -> None:
    caplog.set_level(logging.WARNING)

    principal.avisar_se_root_padrao(settings)

    assert "ROOT_INITIAL_PASSWORD" in caplog.text
    assert settings.root_initial_password not in caplog.text


def test_nao_deveria_avisar_quando_a_senha_do_root_foi_definida(
    caplog: pytest.LogCaptureFixture, settings: Settings
) -> None:
    caplog.set_level(logging.WARNING)

    principal.avisar_se_root_padrao(
        settings.model_copy(update={"root_initial_password": "Outra#Senha-9"})
    )

    assert caplog.records == []
