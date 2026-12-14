"""Histórico do chat: consulta, remoção e isolamento entre usuários (spec ai-assistant-chat)."""

import uuid
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.config import Settings, get_settings
from app.models import MensagemChat
from app.models.enums import PapelChat

_HISTORICO = "/api/ia/chat/historico"


async def _gravar(
    engine: AsyncEngine, usuario_id: str, quando: datetime, pergunta: str, resposta: str
) -> None:
    dono = uuid.UUID(usuario_id)
    async with async_sessionmaker(engine)() as session:
        session.add_all(
            [
                MensagemChat(
                    usuario_id=dono, papel=PapelChat.Usuario, conteudo=pergunta, criado_em=quando
                ),
                MensagemChat(
                    usuario_id=dono,
                    papel=PapelChat.Assistente,
                    conteudo=resposta,
                    criado_em=quando,
                ),
            ]
        )
        await session.commit()


async def _total(engine: AsyncEngine, usuario_id: str) -> int:
    async with async_sessionmaker(engine)() as session:
        return (
            await session.scalar(
                select(func.count())
                .select_from(MensagemChat)
                .where(MensagemChat.usuario_id == uuid.UUID(usuario_id))
            )
            or 0
        )


async def test_conversa_de_ontem_esta_disponivel_hoje_em_ordem_cronologica(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine
) -> None:
    ontem = datetime.now(UTC) - timedelta(days=1)
    await _gravar(engine, ana["usuario"]["id"], ontem, "pergunta de ontem", "resposta de ontem")
    await _gravar(engine, ana["usuario"]["id"], ontem + timedelta(hours=1), "p2", "r2")

    resposta = await client.get(_HISTORICO, headers=ana["headers"])

    assert resposta.status_code == 200
    mensagens = resposta.json()
    assert [m["conteudo"] for m in mensagens] == [
        "pergunta de ontem",
        "resposta de ontem",
        "p2",
        "r2",
    ]
    assert [m["papel"] for m in mensagens] == [0, 1, 0, 1]
    assert set(mensagens[0]) == {"id", "papel", "conteudo", "criadoEm"}


async def test_sem_conversas_o_historico_vem_vazio(client: httpx.AsyncClient, ana: dict) -> None:
    resposta = await client.get(_HISTORICO, headers=ana["headers"])

    assert resposta.status_code == 200
    assert resposta.json() == []


async def test_limite_devolve_as_mais_recentes_e_valores_invalidos_sao_recusados(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine
) -> None:
    base = datetime.now(UTC) - timedelta(days=2)
    for numero in range(5):
        await _gravar(
            engine, ana["usuario"]["id"], base + timedelta(hours=numero), f"p{numero}", f"r{numero}"
        )

    ultimas = await client.get(f"{_HISTORICO}?limite=3", headers=ana["headers"])

    assert [m["conteudo"] for m in ultimas.json()] == ["r3", "p4", "r4"]
    for invalido in ("0", "-1", "501", "abc"):
        resposta = await client.get(f"{_HISTORICO}?limite={invalido}", headers=ana["headers"])
        assert resposta.status_code == 422, invalido


async def test_historico_de_um_usuario_nunca_aparece_para_outro(
    client: httpx.AsyncClient, ana: dict, bruno: dict, engine: AsyncEngine
) -> None:
    agora = datetime.now(UTC)
    await _gravar(engine, ana["usuario"]["id"], agora, "pergunta-da-ana", "resposta-da-ana")
    await _gravar(engine, bruno["usuario"]["id"], agora, "SEGREDO-DO-BRUNO", "resposta-do-bruno")

    da_ana = await client.get(_HISTORICO, headers=ana["headers"])

    assert "SEGREDO-DO-BRUNO" not in da_ana.text
    assert "resposta-do-bruno" not in da_ana.text
    assert len(da_ana.json()) == 2


async def test_apagar_historico_remove_tudo_do_usuario_e_so_dele(
    client: httpx.AsyncClient, ana: dict, bruno: dict, engine: AsyncEngine
) -> None:
    agora = datetime.now(UTC)
    await _gravar(engine, ana["usuario"]["id"], agora, "p", "r")
    await _gravar(engine, bruno["usuario"]["id"], agora, "p", "r")

    resposta = await client.delete(_HISTORICO, headers=ana["headers"])

    assert resposta.status_code == 204
    assert await _total(engine, ana["usuario"]["id"]) == 0
    assert await _total(engine, bruno["usuario"]["id"]) == 2
    assert (await client.get(_HISTORICO, headers=ana["headers"])).json() == []


async def test_apagar_historico_vazio_tambem_responde_204(
    client: httpx.AsyncClient, ana: dict
) -> None:
    assert (await client.delete(_HISTORICO, headers=ana["headers"])).status_code == 204


@pytest.mark.parametrize("metodo", ["GET", "DELETE"])
async def test_sem_token_responde_401_e_nada_e_apagado(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine, metodo: str
) -> None:
    await _gravar(engine, ana["usuario"]["id"], datetime.now(UTC), "p", "r")

    resposta = await client.request(metodo, _HISTORICO)

    assert resposta.status_code == 401
    assert await _total(engine, ana["usuario"]["id"]) == 2


async def test_consultar_e_apagar_o_historico_funcionam_com_a_ia_desligada_no_ambiente(
    api: FastAPI,
    settings: Settings,
    client: httpx.AsyncClient,
    ana: dict,
    engine: AsyncEngine,
) -> None:
    """O direito de ver e apagar os próprios dados não depende de a IA estar ligada."""
    sem_ia = settings.model_copy(update={"ia_chaves_criptografia": ""})
    api.dependency_overrides[get_settings] = lambda: sem_ia
    await _gravar(engine, ana["usuario"]["id"], datetime.now(UTC), "p", "r")

    assert (await client.get(_HISTORICO, headers=ana["headers"])).status_code == 200
    assert (await client.delete(_HISTORICO, headers=ana["headers"])).status_code == 204
    assert await _total(engine, ana["usuario"]["id"]) == 0
