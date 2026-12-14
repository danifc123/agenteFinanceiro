"""Cenário "Cópia do banco sem a configuração do ambiente" (spec ai-provider)."""

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import Settings, get_settings
from app.exceptions import ErroCriptografia
from app.ia.criptografia import CofreDeChaves

_CHAVE = "sk-chave-em-repouso-ABCD1234"


@pytest.fixture
def chave_do_ambiente() -> str:
    return Fernet.generate_key().decode()


@pytest.fixture(autouse=True)
def ia_habilitada(api: FastAPI, settings: Settings, chave_do_ambiente: str) -> None:
    com_ia = settings.model_copy(update={"ia_chaves_criptografia": chave_do_ambiente})
    api.dependency_overrides[get_settings] = lambda: com_ia


async def _cadastrar(client: httpx.AsyncClient, headers: dict[str, str]) -> None:
    resposta = await client.post(
        "/api/ia/provedor",
        json={"provedor": 0, "modelo": "m", "chaveApi": _CHAVE, "consentimento": True},
        headers=headers,
    )
    assert resposta.status_code == 201


async def _linhas_cruas(engine: AsyncEngine) -> list[tuple]:
    """Lê as colunas direto do banco, como quem tem só uma cópia do arquivo."""
    async with engine.connect() as conexao:
        resultado = await conexao.execute(text('SELECT * FROM "ConfiguracoesIA"'))
        return [tuple(linha) for linha in resultado]


async def test_valor_guardado_no_banco_nao_e_nem_contem_a_chave(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine
) -> None:
    await _cadastrar(client, ana["headers"])

    linhas = await _linhas_cruas(engine)

    assert len(linhas) == 1
    todas_as_colunas = " ".join(str(valor) for valor in linhas[0])
    assert _CHAVE not in todas_as_colunas
    assert _CHAVE[:-4] not in todas_as_colunas


async def test_copia_do_banco_sem_a_chave_do_ambiente_nao_revela_a_chave(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine
) -> None:
    await _cadastrar(client, ana["headers"])
    async with engine.connect() as conexao:
        guardado = (
            await conexao.execute(text('SELECT "ChaveCriptografada" FROM "ConfiguracoesIA"'))
        ).scalar_one()
    cofre_de_quem_so_tem_o_banco = CofreDeChaves([Fernet.generate_key().decode()])

    with pytest.raises(ErroCriptografia):
        cofre_de_quem_so_tem_o_banco.decifrar(guardado)


async def test_com_a_chave_do_ambiente_o_valor_guardado_e_decifravel(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine, chave_do_ambiente: str
) -> None:
    await _cadastrar(client, ana["headers"])
    async with engine.connect() as conexao:
        guardado = (
            await conexao.execute(text('SELECT "ChaveCriptografada" FROM "ConfiguracoesIA"'))
        ).scalar_one()

    assert CofreDeChaves([chave_do_ambiente]).decifrar(guardado) == _CHAVE
