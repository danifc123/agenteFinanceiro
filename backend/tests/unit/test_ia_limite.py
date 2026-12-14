"""Limite de uso por usuário em janela deslizante (D7), com relógio falso."""

import uuid

import pytest

from app.exceptions import LimiteExcedido
from app.ia.limite import LimitadorDeUso


class RelogioFalso:
    def __init__(self) -> None:
        self.agora = 1000.0

    def __call__(self) -> float:
        return self.agora

    def avancar(self, segundos: float) -> None:
        self.agora += segundos


def _limitador(maximo: int, relogio: RelogioFalso) -> LimitadorDeUso:
    return LimitadorDeUso(maximo=maximo, janela_segundos=60, relogio=relogio)


def test_permite_ate_o_maximo_e_recusa_a_seguinte_dentro_da_janela() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(5, relogio)
    usuario = uuid.uuid4()

    for _ in range(5):
        limitador.registrar(usuario)

    with pytest.raises(LimiteExcedido):
        limitador.registrar(usuario)


def test_informa_quantos_segundos_faltam_para_liberar_a_proxima() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(2, relogio)
    usuario = uuid.uuid4()
    limitador.registrar(usuario)
    relogio.avancar(10)
    limitador.registrar(usuario)
    relogio.avancar(5)

    with pytest.raises(LimiteExcedido) as erro:
        limitador.registrar(usuario)

    assert erro.value.retry_after_segundos == 45
    assert erro.value.cabecalhos["Retry-After"] == "45"


def test_usuarios_diferentes_nao_interferem_entre_si() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(1, relogio)
    ana = uuid.uuid4()
    bruno = uuid.uuid4()
    limitador.registrar(ana)

    limitador.registrar(bruno)

    with pytest.raises(LimiteExcedido):
        limitador.registrar(ana)


def test_a_janela_desliza_e_libera_depois_de_60_segundos() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(2, relogio)
    usuario = uuid.uuid4()
    limitador.registrar(usuario)
    relogio.avancar(30)
    limitador.registrar(usuario)
    relogio.avancar(1)
    with pytest.raises(LimiteExcedido):
        limitador.registrar(usuario)

    relogio.avancar(29)  # 60 s depois da primeira chamada

    limitador.registrar(usuario)


def test_tentativa_recusada_nao_consome_cota() -> None:
    relogio = RelogioFalso()
    limitador = _limitador(1, relogio)
    usuario = uuid.uuid4()
    limitador.registrar(usuario)
    relogio.avancar(10)
    with pytest.raises(LimiteExcedido):
        limitador.registrar(usuario)

    relogio.avancar(50)  # 60 s depois da única chamada aceita

    limitador.registrar(usuario)


def test_limitadores_de_escopos_diferentes_sao_independentes() -> None:
    relogio = RelogioFalso()
    teste_de_chave = _limitador(1, relogio)
    chat = _limitador(1, relogio)
    usuario = uuid.uuid4()

    teste_de_chave.registrar(usuario)

    chat.registrar(usuario)


def test_maximo_invalido_e_recusado() -> None:
    with pytest.raises(ValueError, match="maior que zero"):
        LimitadorDeUso(maximo=0, janela_segundos=60)
