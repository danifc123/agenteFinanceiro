"""A autenticação confere que o usuário do token ainda existe (D10)."""

import uuid

import httpx

from app.config import Settings
from app.models.enums import TipoUsuario
from app.security import criar_token


def _cabecalho(settings: Settings, usuario_id: uuid.UUID, tipo: TipoUsuario) -> dict[str, str]:
    token = criar_token(usuario_id, "fantasma@exemplo.com", tipo, settings)
    return {"Authorization": f"Bearer {token}"}


async def test_token_valido_de_usuario_inexistente_recebe_401_em_rota_protegida(
    client: httpx.AsyncClient, settings: Settings
) -> None:
    headers = _cabecalho(settings, uuid.uuid4(), TipoUsuario.Normal)

    resposta = await client.get("/api/despesas", headers=headers)

    assert resposta.status_code == 401
    assert "message" in resposta.json()


async def test_token_de_root_inexistente_tambem_recebe_401(
    client: httpx.AsyncClient, settings: Settings
) -> None:
    headers = _cabecalho(settings, uuid.uuid4(), TipoUsuario.Root)

    resposta = await client.get("/api/usuarios", headers=headers)

    assert resposta.status_code == 401


async def test_token_de_usuario_existente_continua_funcionando(
    client: httpx.AsyncClient, ana: dict
) -> None:
    resposta = await client.get("/api/despesas", headers=ana["headers"])

    assert resposta.status_code == 200


async def test_rota_publica_nao_exige_que_o_usuario_exista(client: httpx.AsyncClient) -> None:
    resposta = await client.get("/health")

    assert resposta.status_code == 200
