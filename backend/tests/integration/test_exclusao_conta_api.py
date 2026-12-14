"""DELETE /api/usuarios/{id} (spec account-deletion): exclusão da própria conta com a senha."""

import uuid
from datetime import UTC, datetime

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker

from app.config import Settings, get_settings
from app.dependencies import get_limitador_exclusao
from app.ia.limite import LimitadorDeUso
from app.models import Base, MensagemChat
from app.models.enums import PapelChat
from tests.conftest import login_root, registrar

_SENHA = "Senha@123"  # a mesma que `registrar` usa
_CHAVE_IA = "sk-chave-que-sera-apagada-1234"


class RelogioFalso:
    def __init__(self) -> None:
        self.agora = 1000.0

    def __call__(self) -> float:
        return self.agora


@pytest.fixture(autouse=True)
def ia_ligada(api: FastAPI, settings: Settings) -> None:
    com_ia = settings.model_copy(update={"ia_chaves_criptografia": Fernet.generate_key().decode()})
    api.dependency_overrides[get_settings] = lambda: com_ia


@pytest.fixture
def relogio(api: FastAPI) -> RelogioFalso:
    relogio = RelogioFalso()
    limitador = LimitadorDeUso(maximo=5, janela_segundos=60, relogio=relogio)
    api.dependency_overrides[get_limitador_exclusao] = lambda: limitador
    return relogio


def _rota(usuario: dict) -> str:
    return f"/api/usuarios/{usuario['usuario']['id']}"


async def _excluir(client: httpx.AsyncClient, usuario: dict, senha: str | None, alvo=None):
    corpo = {} if senha is None else {"senha": senha}
    return await client.request(
        "DELETE", _rota(alvo or usuario), json=corpo, headers=usuario["headers"]
    )


async def _popular(client: httpx.AsyncClient, engine: AsyncEngine, usuario: dict) -> None:
    """Dá ao usuário ao menos uma linha em cada tabela que tem UsuarioId."""
    cabecalhos = usuario["headers"]
    categoria = await client.post(
        "/api/categorias", json={"nome": "Mercado", "tipo": 1}, headers=cabecalhos
    )
    assert categoria.status_code == 201, categoria.text
    for rota in ("despesas", "receitas"):
        resposta = await client.post(
            f"/api/{rota}",
            json={
                "data": "2026-12-05T12:00:00Z",
                "descricao": f"{rota}-de-{usuario['usuario']['nome']}",
                "valor": 10,
                "categoriaId": categoria.json()["id"],
            },
            headers=cabecalhos,
        )
        assert resposta.status_code == 201, resposta.text
    plano = await client.post(
        "/api/planos-investimento",
        json={
            "aporteMensal": 100,
            "nome": "Plano",
            "objetivo": 1,
            "perfilRisco": 1,
            "prazoAnos": 5,
            "taxaAnual": 8,
            "valorInicial": 1000,
        },
        headers=cabecalhos,
    )
    assert plano.status_code == 201, plano.text
    configuracao = await client.post(
        "/api/ia/provedor",
        json={"provedor": 0, "modelo": "m", "chaveApi": _CHAVE_IA, "consentimento": True},
        headers=cabecalhos,
    )
    assert configuracao.status_code == 201, configuracao.text
    meta = await client.post(
        "/api/meta-aposentadoria",
        json={"dataNascimento": "1991-06-01", "idadeDesejada": 90, "rendaMensalDesejada": 8000},
        headers=cabecalhos,
    )
    assert meta.status_code == 201, meta.text
    async with async_sessionmaker(engine)() as session:
        dono = uuid.UUID(usuario["usuario"]["id"])
        session.add_all(
            [
                MensagemChat(usuario_id=dono, papel=PapelChat.Usuario, conteudo="p"),
                MensagemChat(
                    usuario_id=dono,
                    papel=PapelChat.Assistente,
                    conteudo="r",
                    criado_em=datetime.now(UTC),
                ),
            ]
        )
        await session.commit()


def _tabelas_do_usuario() -> list:
    return [t for t in Base.metadata.sorted_tables if "UsuarioId" in t.c]


async def _linhas(engine: AsyncEngine, usuario: dict) -> dict[str, list[tuple[str, ...]]]:
    """Linhas do usuário em toda tabela com UsuarioId, mais a dele em Usuarios."""
    dono = uuid.UUID(usuario["usuario"]["id"])
    resultado: dict[str, list[tuple[str, ...]]] = {}
    async with engine.connect() as conexao:
        for tabela in _tabelas_do_usuario():
            linhas = (await conexao.execute(select(tabela).where(tabela.c.UsuarioId == dono))).all()
            resultado[tabela.name] = sorted(tuple(map(str, linha)) for linha in linhas)
        usuarios = Base.metadata.tables["Usuarios"]
        linhas = (await conexao.execute(select(usuarios).where(usuarios.c.Id == dono))).all()
        resultado["Usuarios"] = sorted(tuple(map(str, linha)) for linha in linhas)
    return resultado


def test_a_fotografia_cobre_todas_as_tabelas_que_guardam_dados_do_usuario() -> None:
    """Sensor: tabela nova com UsuarioId entra automaticamente nos testes de exclusão."""
    nomes = {t.name for t in _tabelas_do_usuario()}

    assert {
        "Categorias",
        "ConfiguracoesIA",
        "Despesas",
        "MensagensChat",
        "MetasAposentadoria",
        "PlanosInvestimento",
        "Receitas",
    } <= nomes


async def test_exclusao_com_a_senha_correta_apaga_a_conta_e_tudo_dela_inclusive_os_planos(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine, relogio: RelogioFalso
) -> None:
    await _popular(client, engine, ana)
    antes = await _linhas(engine, ana)
    assert all(antes[t.name] for t in _tabelas_do_usuario()), "o usuário deve ter dados em tudo"

    resposta = await _excluir(client, ana, _SENHA)

    assert resposta.status_code == 204
    depois = await _linhas(engine, ana)
    assert {tabela: linhas for tabela, linhas in depois.items() if linhas} == {}
    assert depois["PlanosInvestimento"] == []


async def test_dados_de_outro_usuario_ficam_intactos_inclusive_categorias_do_sistema(
    client: httpx.AsyncClient, ana: dict, bruno: dict, engine: AsyncEngine, relogio: RelogioFalso
) -> None:
    await _popular(client, engine, ana)
    await _popular(client, engine, bruno)
    do_bruno_antes = await _linhas(engine, bruno)
    sistema_antes = (await client.get("/api/categorias/sistema", headers=bruno["headers"])).json()

    await _excluir(client, ana, _SENHA)

    assert await _linhas(engine, bruno) == do_bruno_antes
    sistema_depois = (await client.get("/api/categorias/sistema", headers=bruno["headers"])).json()
    assert sistema_depois == sistema_antes
    assert sistema_depois, "deveria haver categorias do sistema"


async def test_senha_errada_recusa_dizendo_que_nao_confere_e_nao_apaga_nada(
    client: httpx.AsyncClient,
    ana: dict,
    engine: AsyncEngine,
    relogio: RelogioFalso,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await _popular(client, engine, ana)
    antes = await _linhas(engine, ana)

    resposta = await _excluir(client, ana, "SenhaErrada@999")

    assert resposta.status_code == 400  # 401 faria o app achar que a sessão expirou
    assert "senha não confere" in resposta.json()["message"]
    assert await _linhas(engine, ana) == antes
    assert "SenhaErrada@999" not in resposta.text
    assert "SenhaErrada@999" not in caplog.text


@pytest.mark.parametrize("senha", [None, ""])
async def test_senha_ausente_ou_vazia_recusa_com_erro_de_validacao_e_nao_apaga_nada(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine, relogio: RelogioFalso, senha
) -> None:
    await _popular(client, engine, ana)
    antes = await _linhas(engine, ana)

    resposta = await _excluir(client, ana, senha)

    assert resposta.status_code == 422
    assert await _linhas(engine, ana) == antes


async def test_delete_sem_corpo_nenhum_tambem_e_recusado(
    client: httpx.AsyncClient, ana: dict, relogio: RelogioFalso
) -> None:
    resposta = await client.delete(_rota(ana), headers=ana["headers"])

    assert resposta.status_code == 422


async def test_root_nao_pode_excluir_a_propria_conta(
    client: httpx.AsyncClient, engine: AsyncEngine, relogio: RelogioFalso
) -> None:
    cabecalhos = await login_root(client)
    lista = await client.get("/api/usuarios", headers=cabecalhos)
    root = next(u for u in lista.json() if u["email"] == "root@financecontrol.local")
    como_root = {"headers": cabecalhos, "usuario": root}

    resposta = await _excluir(client, como_root, "Root@123")

    assert resposta.status_code == 403
    assert "Root" in resposta.json()["message"]
    assert (await client.get(f"/api/usuarios/{root['id']}", headers=cabecalhos)).status_code == 200


async def test_usuario_nao_exclui_a_conta_de_outro_nem_com_a_propria_senha(
    client: httpx.AsyncClient, ana: dict, bruno: dict, engine: AsyncEngine, relogio: RelogioFalso
) -> None:
    await _popular(client, engine, bruno)
    antes = await _linhas(engine, bruno)

    resposta = await _excluir(client, ana, _SENHA, alvo=bruno)

    assert resposta.status_code == 403
    assert await _linhas(engine, bruno) == antes


async def test_root_tambem_nao_exclui_a_conta_de_outro(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine, relogio: RelogioFalso
) -> None:
    cabecalhos = await login_root(client)
    antes = await _linhas(engine, ana)

    resposta = await client.request(
        "DELETE", _rota(ana), json={"senha": "Root@123"}, headers=cabecalhos
    )

    assert resposta.status_code == 403
    assert await _linhas(engine, ana) == antes


async def test_sem_token_responde_401_e_nada_e_apagado(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine, relogio: RelogioFalso
) -> None:
    antes = await _linhas(engine, ana)

    resposta = await client.request("DELETE", _rota(ana), json={"senha": _SENHA})

    assert resposta.status_code == 401
    assert await _linhas(engine, ana) == antes


async def test_token_anterior_a_exclusao_passa_a_responder_401_em_qualquer_rota(
    client: httpx.AsyncClient, ana: dict, relogio: RelogioFalso
) -> None:
    assert (await _excluir(client, ana, _SENHA)).status_code == 204

    for caminho in (
        "/api/despesas",
        "/api/ia/chat/historico",
        _rota(ana),
        "/api/categorias/minhas",
    ):
        resposta = await client.get(caminho, headers=ana["headers"])
        assert resposta.status_code == 401, caminho


async def test_o_mesmo_email_pode_ser_registrado_de_novo_e_nasce_sem_dados_antigos(
    client: httpx.AsyncClient, ana: dict, engine: AsyncEngine, relogio: RelogioFalso
) -> None:
    await _popular(client, engine, ana)
    await _excluir(client, ana, _SENHA)

    nova = await registrar(client, "ana@exemplo.com", "Ana de novo")

    assert (await client.get("/api/despesas", headers=nova["headers"])).json() == []
    assert (await client.get("/api/ia/provedor", headers=nova["headers"])).status_code == 404


async def test_tentativas_de_senha_sao_limitadas_a_5_por_minuto_por_usuario(
    client: httpx.AsyncClient, ana: dict, bruno: dict, engine: AsyncEngine, relogio: RelogioFalso
) -> None:
    for _ in range(5):
        assert (await _excluir(client, ana, "errada")).status_code == 400

    bloqueada = await _excluir(client, ana, _SENHA)  # nem a senha certa passa no limite

    assert bloqueada.status_code == 429
    assert "Retry-After" in bloqueada.headers
    assert (await _linhas(engine, ana))["Usuarios"], "a conta de Ana não pode ter sido apagada"
    assert (await _excluir(client, bruno, "errada")).status_code == 400  # outro usuário não sofre
    relogio.agora += 61
    assert (await _excluir(client, ana, _SENHA)).status_code == 204
