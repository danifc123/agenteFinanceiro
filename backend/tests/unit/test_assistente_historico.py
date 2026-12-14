"""Janela de histórico enviada ao provedor: alternada e começando por mensagem de usuário."""

import uuid

from app.ia.provedor import MensagemIA
from app.models import MensagemChat
from app.models.enums import PapelChat
from app.services.assistente import janela_de_historico

_USUARIO = uuid.uuid4()


def _m(papel: PapelChat, texto: str) -> MensagemChat:
    return MensagemChat(usuario_id=_USUARIO, papel=papel, conteudo=texto)


U, A = PapelChat.Usuario, PapelChat.Assistente


def test_historico_vazio_nao_envia_nada() -> None:
    assert janela_de_historico([]) == []


def test_pares_normais_passam_intactos() -> None:
    historico = [_m(U, "p1"), _m(A, "r1"), _m(U, "p2"), _m(A, "r2")]

    assert janela_de_historico(historico) == [
        MensagemIA("user", "p1"),
        MensagemIA("assistant", "r1"),
        MensagemIA("user", "p2"),
        MensagemIA("assistant", "r2"),
    ]


def test_resposta_orfa_no_comeco_e_descartada_quando_a_retencao_apagou_a_pergunta() -> None:
    historico = [_m(A, "r0 sem pergunta"), _m(U, "p1"), _m(A, "r1")]

    assert [m.papel for m in janela_de_historico(historico)] == ["user", "assistant"]
    assert janela_de_historico(historico)[0].conteudo == "p1"


def test_pergunta_sem_resposta_no_fim_e_descartada_para_a_nova_nao_ficar_repetida() -> None:
    historico = [_m(U, "p1"), _m(A, "r1"), _m(U, "p2 sem resposta")]

    assert janela_de_historico(historico)[-1] == MensagemIA("assistant", "r1")


def test_papeis_repetidos_mantem_o_mais_recente() -> None:
    historico = [_m(U, "p1"), _m(U, "p1b"), _m(A, "r1"), _m(A, "r1b")]

    assert janela_de_historico(historico) == [
        MensagemIA("user", "p1b"),
        MensagemIA("assistant", "r1b"),
    ]


def test_so_respostas_resulta_em_historico_vazio() -> None:
    assert janela_de_historico([_m(A, "r1"), _m(A, "r2")]) == []
