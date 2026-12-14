"""Jornada ponta a ponta do assistente: cadastro até a exclusão da conta (provedor fake)."""

from datetime import date

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI

from app.config import Settings, get_settings
from app.dependencies import get_fabrica_provedor, get_hoje, get_limitador_chat
from app.ia.limite import LimitadorDeUso
from tests.fakes.provedor_ia import ProvedorIAFake

_CHAVE = "sk-chave-da-jornada-WXYZ9876"
_SENHA = "Senha@123"


@pytest.fixture
def chaves_usadas() -> list[str]:
    return []


@pytest.fixture
def fake(api: FastAPI, settings: Settings, chaves_usadas: list[str]) -> ProvedorIAFake:
    com_ia = settings.model_copy(update={"ia_chaves_criptografia": Fernet.generate_key().decode()})
    fake = ProvedorIAFake(resposta="Você economizou {{economizado_2026_12}} em dezembro.")
    api.dependency_overrides[get_settings] = lambda: com_ia

    def fabrica(configuracao: object, chave: str) -> ProvedorIAFake:
        chaves_usadas.append(chave)
        return fake

    api.dependency_overrides[get_fabrica_provedor] = lambda: fabrica
    api.dependency_overrides[get_hoje] = lambda: date(2026, 12, 14)
    limitador = LimitadorDeUso(maximo=10, janela_segundos=60)
    api.dependency_overrides[get_limitador_chat] = lambda: limitador
    return fake


async def test_deveria_percorrer_do_cadastro_ate_a_exclusao_da_conta_com_o_assistente(
    client: httpx.AsyncClient, fake: ProvedorIAFake
) -> None:
    # Arrange: cadastro e login
    registro = await client.post(
        "/api/auth/registro",
        json={"nome": "Jornada", "email": "jornada@exemplo.com", "senha": _SENHA},
    )
    assert registro.status_code == 200
    usuario_id = registro.json()["usuario"]["id"]
    headers = {"Authorization": f"Bearer {registro.json()['token']}"}

    # Act: provedor, teste da chave, meta, receita e despesa
    provedor = await client.post(
        "/api/ia/provedor",
        json={"provedor": 0, "modelo": "m", "chaveApi": _CHAVE, "consentimento": True},
        headers=headers,
    )
    teste = await client.post("/api/ia/provedor/teste", headers=headers)
    meta = await client.post(
        "/api/meta-aposentadoria",
        json={"dataNascimento": "1991-06-01", "idadeDesejada": 60, "rendaMensalDesejada": 8000},
        headers=headers,
    )
    for rota, valor in (("receitas", 5000), ("despesas", 1200)):
        await client.post(
            f"/api/{rota}",
            json={"valor": valor, "data": "2026-12-05T12:00:00Z", "descricao": "Lançamento"},
            headers=headers,
        )
    conversa = await client.post(
        "/api/ia/chat", json={"pergunta": "Quanto economizei em dezembro?"}, headers=headers
    )
    historico = await client.get("/api/ia/chat/historico", headers=headers)
    apagado = await client.delete("/api/ia/chat/historico", headers=headers)
    historico_vazio = await client.get("/api/ia/chat/historico", headers=headers)
    exclusao = await client.request(
        "DELETE", f"/api/usuarios/{usuario_id}", json={"senha": _SENHA}, headers=headers
    )
    depois = await client.get("/api/despesas", headers=headers)

    # Assert
    assert provedor.status_code == 201
    assert _CHAVE not in provedor.text
    assert teste.status_code == 200
    assert meta.status_code == 201
    assert conversa.status_code == 200
    assert "R$ 3.800,00" in conversa.json()["resposta"]
    assert conversa.json()["verificada"] is True
    assert len(historico.json()) == 2
    assert apagado.status_code == 204
    assert historico_vazio.json() == []
    assert exclusao.status_code == 204
    assert depois.status_code == 401
    assert len(fake.chamadas) == 1


async def test_consentimento_revogado_e_troca_de_chave_valem_na_conversa(
    client: httpx.AsyncClient, fake: ProvedorIAFake, chaves_usadas: list[str]
) -> None:
    # Arrange
    registro = await client.post(
        "/api/auth/registro",
        json={"nome": "Troca", "email": "troca@exemplo.com", "senha": _SENHA},
    )
    headers = {"Authorization": f"Bearer {registro.json()['token']}"}
    corpo = {"provedor": 0, "modelo": "m", "chaveApi": _CHAVE, "consentimento": True}
    nova_chave = "sk-chave-nova-da-jornada-NNNN1234"
    pergunta = {"pergunta": "Oi"}
    await client.post("/api/ia/provedor", json=corpo, headers=headers)

    # Act
    substituida = await client.put(
        "/api/ia/provedor", json={**corpo, "chaveApi": nova_chave}, headers=headers
    )
    com_chave_nova = await client.post("/api/ia/chat", json=pergunta, headers=headers)
    removida = await client.delete("/api/ia/provedor", headers=headers)
    sem_provedor = await client.post("/api/ia/chat", json=pergunta, headers=headers)
    sem_consentimento = await client.post(
        "/api/ia/provedor", json={**corpo, "consentimento": False}, headers=headers
    )

    # Assert
    assert substituida.status_code == 200
    assert com_chave_nova.status_code == 200
    assert chaves_usadas == [nova_chave]  # a antiga deixou de ser usada
    assert removida.status_code == 204
    assert sem_provedor.status_code == 400
    assert sem_consentimento.status_code == 422
    assert len(fake.chamadas) == 1  # nenhum dado foi enviado depois da remoção
