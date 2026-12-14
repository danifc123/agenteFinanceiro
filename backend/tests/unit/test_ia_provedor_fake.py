"""O fake nomeado que substitui o provedor real nos testes se comporta como o contrato exige."""

import pytest

from app.exceptions import ChaveRecusada
from app.ia.provedor import MensagemIA, ProvedorIA
from tests.fakes.provedor_ia import ProvedorIAFake


async def test_fake_devolve_a_resposta_programada_e_registra_o_que_recebeu() -> None:
    fake = ProvedorIAFake(resposta="Você gastou {{total}}.")
    mensagens = [MensagemIA(papel="user", conteudo="Quanto gastei?")]

    resposta = await fake.completar(sistema="persona", mensagens=mensagens)

    assert resposta == "Você gastou {{total}}."
    assert fake.chamadas[0].sistema == "persona"
    assert fake.chamadas[0].mensagens == mensagens


async def test_fake_levanta_a_falha_programada_sem_devolver_resposta() -> None:
    fake = ProvedorIAFake(falha=ChaveRecusada())

    with pytest.raises(ChaveRecusada):
        await fake.completar(sistema="persona", mensagens=[])

    assert len(fake.chamadas) == 1


async def test_fake_testar_levanta_a_falha_programada_e_conta_a_chamada() -> None:
    fake = ProvedorIAFake(falha=ChaveRecusada())

    with pytest.raises(ChaveRecusada):
        await fake.testar()

    assert fake.testes == 1


def test_fake_cumpre_o_contrato_do_provedor() -> None:
    provedor: ProvedorIA = ProvedorIAFake()

    assert provedor is not None
