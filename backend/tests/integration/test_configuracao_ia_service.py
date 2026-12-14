"""Cadastro, consulta, substituição e remoção da configuração de IA (service + repository)."""

import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from cryptography.fernet import Fernet
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.exceptions import ErroNegocio, NaoEncontrado
from app.ia.criptografia import CofreDeChaves
from app.ia.ssrf import EnderecoNaoPermitido
from app.models import Usuario
from app.models.enums import TipoProvedorIA
from app.repositories.configuracao_ia import ConfiguracaoIARepository
from app.schemas.ia import ConfiguracaoIARequest
from app.services.ia import ConfiguracaoIAService

_CHAVE_ANTIGA = "sk-antiga-ABCD1111"
_CHAVE_NOVA = "sk-nova-EFGH2222"


async def _resolver_publico(host: str, porta: int) -> list[str]:
    return ["93.184.216.34"]


async def _resolver_interno(host: str, porta: int) -> list[str]:
    return ["10.0.0.5"]


def _pedido(
    chave: str = _CHAVE_ANTIGA,
    provedor: TipoProvedorIA = TipoProvedorIA.Anthropic,
    endereco: str | None = None,
    modelo: str = "modelo-x",
) -> ConfiguracaoIARequest:
    return ConfiguracaoIARequest(
        chaveApi=chave,
        consentimento=True,
        enderecoBase=endereco,
        modelo=modelo,
        provedor=provedor,
    )


@pytest_asyncio.fixture
async def session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    async with async_sessionmaker(engine, expire_on_commit=False)() as sessao:
        yield sessao


@pytest_asyncio.fixture
async def ana(session: AsyncSession) -> uuid.UUID:
    return await _usuario(session, "ana@exemplo.com")


@pytest_asyncio.fixture
async def bruno(session: AsyncSession) -> uuid.UUID:
    return await _usuario(session, "bruno@exemplo.com")


async def _usuario(session: AsyncSession, email: str) -> uuid.UUID:
    usuario = Usuario(nome=email, email=email, senha_hash="x")
    session.add(usuario)
    await session.commit()
    return usuario.id


@pytest.fixture
def cofre() -> CofreDeChaves:
    return CofreDeChaves([Fernet.generate_key().decode()])


def _service(session: AsyncSession, cofre: CofreDeChaves, resolver=_resolver_publico):
    return ConfiguracaoIAService(ConfiguracaoIARepository(session), cofre, resolver)


async def _valor_no_banco(session: AsyncSession, usuario_id: uuid.UUID) -> str:
    resultado = await session.execute(
        text('SELECT "ChaveCriptografada" FROM "ConfiguracoesIA" WHERE "UsuarioId" = :id'),
        {"id": usuario_id.hex},
    )
    return resultado.scalar_one()


async def test_cadastro_guarda_a_chave_cifrada_e_so_os_4_ultimos_caracteres(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    configuracao = await _service(session, cofre).cadastrar(ana, _pedido())

    assert configuracao.chave_final4 == "1111"
    assert _CHAVE_ANTIGA not in configuracao.chave_criptografada
    assert cofre.decifrar(configuracao.chave_criptografada) == _CHAVE_ANTIGA
    assert _CHAVE_ANTIGA not in await _valor_no_banco(session, ana)


async def test_consulta_devolve_a_propria_configuracao(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    service = _service(session, cofre)
    await service.cadastrar(ana, _pedido(modelo="modelo-y"))

    configuracao = await service.obter(ana)

    assert configuracao.modelo == "modelo-y"
    assert configuracao.provedor is TipoProvedorIA.Anthropic


async def test_consulta_sem_configuracao_informa_que_nao_existe(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    with pytest.raises(NaoEncontrado):
        await _service(session, cofre).obter(ana)


async def test_segunda_configuracao_e_recusada_e_a_primeira_continua(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    service = _service(session, cofre)
    await service.cadastrar(ana, _pedido())

    with pytest.raises(ErroNegocio, match="uma configuração por usuário"):
        await service.cadastrar(ana, _pedido(chave=_CHAVE_NOVA, provedor=TipoProvedorIA.OpenAI))

    atual = await service.obter(ana)
    assert atual.provedor is TipoProvedorIA.Anthropic
    assert cofre.decifrar(atual.chave_criptografada) == _CHAVE_ANTIGA


async def test_substituicao_da_chave_passa_a_usar_a_nova_e_descarta_a_antiga(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    service = _service(session, cofre)
    await service.cadastrar(ana, _pedido())

    await service.substituir(ana, _pedido(chave=_CHAVE_NOVA))

    atual = await service.obter(ana)
    assert cofre.decifrar(atual.chave_criptografada) == _CHAVE_NOVA
    assert atual.chave_final4 == "2222"
    assert _CHAVE_ANTIGA not in await _valor_no_banco(session, ana)


async def test_substituir_sem_configuracao_previa_informa_que_nao_existe(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    with pytest.raises(NaoEncontrado):
        await _service(session, cofre).substituir(ana, _pedido())


async def test_troca_de_provedor_sem_consentimento_e_recusada_e_a_anterior_continua(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    service = _service(session, cofre)
    await service.cadastrar(ana, _pedido())
    # O schema já recusa consentimento falso na borda; model_construct simula um chamador interno.
    sem_consentimento = ConfiguracaoIARequest.model_construct(
        chave_api=_pedido().chave_api,
        consentimento=False,
        endereco_base=None,
        modelo="modelo-x",
        provedor=TipoProvedorIA.OpenAI,
    )

    with pytest.raises(ErroNegocio, match="consentimento"):
        await service.substituir(ana, sem_consentimento)

    assert (await service.obter(ana)).provedor is TipoProvedorIA.Anthropic


async def test_cadastro_sem_consentimento_e_recusado_e_nada_e_guardado(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    service = _service(session, cofre)
    sem_consentimento = ConfiguracaoIARequest.model_construct(
        chave_api=_pedido().chave_api,
        consentimento=False,
        endereco_base=None,
        modelo="modelo-x",
        provedor=TipoProvedorIA.Anthropic,
    )

    with pytest.raises(ErroNegocio, match="consentimento"):
        await service.cadastrar(ana, sem_consentimento)

    with pytest.raises(NaoEncontrado):
        await service.obter(ana)


async def test_remocao_apaga_a_configuracao_e_a_chave(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    service = _service(session, cofre)
    await service.cadastrar(ana, _pedido())

    await service.remover(ana)

    with pytest.raises(NaoEncontrado):
        await service.obter(ana)
    contagem = await session.scalar(text('SELECT COUNT(*) FROM "ConfiguracoesIA"'))
    assert contagem == 0


async def test_remover_sem_configuracao_informa_que_nao_existe(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    with pytest.raises(NaoEncontrado):
        await _service(session, cofre).remover(ana)


async def test_configuracoes_de_usuarios_diferentes_sao_isoladas(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID, bruno: uuid.UUID
) -> None:
    service = _service(session, cofre)
    await service.cadastrar(ana, _pedido())
    await service.cadastrar(bruno, _pedido(chave=_CHAVE_NOVA, provedor=TipoProvedorIA.Google))

    await service.remover(ana)

    assert (await service.obter(bruno)).provedor is TipoProvedorIA.Google
    with pytest.raises(NaoEncontrado):
        await service.obter(ana)


async def test_generico_com_endereco_publico_e_aceito(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    configuracao = await _service(session, cofre).cadastrar(
        ana, _pedido(provedor=TipoProvedorIA.Generico, endereco="https://api.exemplo.com/v1")
    )

    assert configuracao.endereco_base == "https://api.exemplo.com/v1"


@pytest.mark.parametrize("endereco", ["https://api.exemplo.com/v1", "http://api.exemplo.com/v1"])
async def test_generico_com_endereco_interno_ou_sem_https_e_recusado_e_nada_e_guardado(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID, endereco: str
) -> None:
    service = _service(session, cofre, _resolver_interno)

    with pytest.raises(EnderecoNaoPermitido):
        await service.cadastrar(ana, _pedido(provedor=TipoProvedorIA.Generico, endereco=endereco))

    with pytest.raises(NaoEncontrado):
        await service.obter(ana)


async def test_substituicao_por_endereco_interno_e_recusada_e_a_anterior_continua(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    await _service(session, cofre).cadastrar(ana, _pedido())
    service_interno = _service(session, cofre, _resolver_interno)

    with pytest.raises(EnderecoNaoPermitido):
        await service_interno.substituir(
            ana, _pedido(provedor=TipoProvedorIA.Generico, endereco="https://api.exemplo.com/v1")
        )

    assert (await service_interno.obter(ana)).provedor is TipoProvedorIA.Anthropic


async def test_chave_curta_nao_revela_caracteres_no_final4(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    configuracao = await _service(session, cofre).cadastrar(ana, _pedido(chave="abcd"))

    assert configuracao.chave_final4 == ""


async def test_generico_com_query_no_endereco_e_recusado_no_cadastro_e_nada_e_guardado(
    session: AsyncSession, cofre: CofreDeChaves, ana: uuid.UUID
) -> None:
    service = _service(session, cofre)

    with pytest.raises(EnderecoNaoPermitido, match="parâmetros"):
        await service.cadastrar(
            ana,
            _pedido(provedor=TipoProvedorIA.Generico, endereco="https://api.exemplo.com/v1?k=1"),
        )

    with pytest.raises(NaoEncontrado):
        await service.obter(ana)
