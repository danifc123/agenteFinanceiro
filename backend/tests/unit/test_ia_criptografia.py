"""Criptografia das chaves de API de IA (D4): ida e volta, rotação e falhas sem vazamento."""

import pytest
from cryptography.fernet import Fernet

from app.exceptions import ErroCriptografia
from app.ia.criptografia import CofreDeChaves

_SEGREDO = "sk-ant-segredo-de-teste-1234567890"


def _chave() -> str:
    return Fernet.generate_key().decode()


def test_decifrar_devolve_o_texto_original() -> None:
    cofre = CofreDeChaves([_chave()])

    token = cofre.cifrar(_SEGREDO)

    assert cofre.decifrar(token) == _SEGREDO


def test_valor_cifrado_nao_contem_o_segredo() -> None:
    cofre = CofreDeChaves([_chave()])

    token = cofre.cifrar(_SEGREDO)

    assert _SEGREDO not in token
    assert token != _SEGREDO


def test_cifrar_o_mesmo_texto_duas_vezes_gera_valores_diferentes() -> None:
    cofre = CofreDeChaves([_chave()])

    assert cofre.cifrar(_SEGREDO) != cofre.cifrar(_SEGREDO)


def test_decifrar_com_chave_errada_levanta_erro_sem_vazar_segredo_nem_token() -> None:
    token = CofreDeChaves([_chave()]).cifrar(_SEGREDO)
    outro_cofre = CofreDeChaves([_chave()])

    with pytest.raises(ErroCriptografia) as erro:
        outro_cofre.decifrar(token)

    assert _SEGREDO not in erro.value.mensagem
    assert token not in erro.value.mensagem


def test_decifrar_valor_adulterado_levanta_erro_de_criptografia() -> None:
    cofre = CofreDeChaves([_chave()])
    token = cofre.cifrar(_SEGREDO)
    adulterado = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")

    with pytest.raises(ErroCriptografia):
        cofre.decifrar(adulterado)


def test_decifrar_texto_que_nao_e_um_token_levanta_erro_de_criptografia() -> None:
    cofre = CofreDeChaves([_chave()])

    with pytest.raises(ErroCriptografia):
        cofre.decifrar("isto-nao-e-um-token")


def test_cofre_com_nova_chave_primaria_ainda_decifra_o_que_foi_cifrado_com_a_antiga() -> None:
    antiga = _chave()
    nova = _chave()
    token_antigo = CofreDeChaves([antiga]).cifrar(_SEGREDO)

    cofre_rotacionado = CofreDeChaves([nova, antiga])

    assert cofre_rotacionado.decifrar(token_antigo) == _SEGREDO


def test_a_primeira_chave_da_lista_e_a_que_cifra() -> None:
    antiga = _chave()
    nova = _chave()

    token = CofreDeChaves([nova, antiga]).cifrar(_SEGREDO)

    assert CofreDeChaves([nova]).decifrar(token) == _SEGREDO
    with pytest.raises(ErroCriptografia):
        CofreDeChaves([antiga]).decifrar(token)


def test_rotacionar_recifra_com_a_chave_primaria() -> None:
    antiga = _chave()
    nova = _chave()
    token_antigo = CofreDeChaves([antiga]).cifrar(_SEGREDO)
    cofre = CofreDeChaves([nova, antiga])

    rotacionado = cofre.rotacionar(token_antigo)

    assert CofreDeChaves([nova]).decifrar(rotacionado) == _SEGREDO


def test_cofre_sem_chaves_e_recusado_com_mensagem_clara() -> None:
    with pytest.raises(ValueError, match="ao menos uma chave"):
        CofreDeChaves([])


def test_cofre_com_chave_invalida_e_recusado_sem_ecoar_a_chave() -> None:
    invalida = "chave-invalida-que-nao-deve-aparecer"

    with pytest.raises(ValueError) as erro:
        CofreDeChaves([invalida])

    assert invalida not in str(erro.value)
