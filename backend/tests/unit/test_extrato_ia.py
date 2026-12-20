import json
from datetime import date
from decimal import Decimal

import pytest

from app.ia.extrato_ia import (
    Origem,
    RespostaInvalida,
    Selo,
    interpretar,
    montar_sistema,
)
from app.models.enums import TipoLancamento

HOJE = date(2026, 12, 15)
TEXTO = """
12/11 Mercado Central -45,90
05/11 Salário 3.000,00
10/11 Netflix 39,90
10/11 Pagamento de fatura -1.250,00
11/11 Loja X 3/10 100,00
"""


def _resposta(*linhas: list) -> str:
    return json.dumps(list(linhas))


def _linha(**mudancas) -> list:
    base = {
        "data": "2026-11-12",
        "descricao": "Mercado Central",
        "valor": 45.90,
        "natureza": "D",
        "tipo": "V",
        "categoria": "Alimentação",
        "selo": "",
    }
    return list((base | mudancas).values())


def test_converte_uma_despesa():
    [item] = interpretar(_resposta(_linha()), TEXTO, HOJE)

    assert item.data == date(2026, 11, 12)
    assert item.descricao == "Mercado Central"
    assert item.valor == Decimal("45.90")
    assert not item.receita
    assert item.tipo is TipoLancamento.Variavel
    assert item.categoria == "Alimentação"
    assert item.selo is None


def test_converte_uma_receita_fixa():
    linha = _linha(descricao="Salário", valor=3000, natureza="R", tipo="F")

    [item] = interpretar(_resposta(linha), TEXTO, HOJE)

    assert item.receita
    assert item.valor == Decimal("3000.00")
    assert item.tipo is TipoLancamento.Fixo


def test_aceita_o_json_dentro_de_cerca_de_codigo():
    resposta = f"```json\n{_resposta(_linha())}\n```"

    assert len(interpretar(resposta, TEXTO, HOJE)) == 1


@pytest.mark.parametrize("valor", [99.99, 5.90, 250.00])
def test_descarta_valor_que_nao_esta_no_pdf(valor):
    assert interpretar(_resposta(_linha(valor=valor)), TEXTO, HOJE) == []


@pytest.mark.parametrize("escrito", ["1.250,00", "1250,00", "R$1.250,00", "-1.250,00"])
def test_reconhece_o_valor_nas_grafias_em_reais(escrito):
    assert len(interpretar(_resposta(_linha(valor=1250)), f"linha {escrito} fim", HOJE)) == 1


@pytest.mark.parametrize(
    "linha",
    [
        _linha(data="12/11"),
        _linha(data="2026-13-40"),
        _linha(data="1990-01-01"),
        _linha(data="2030-01-01"),
        _linha(descricao=""),
        _linha(descricao=7),
        _linha(valor="45,90"),
        _linha(valor=True),
        _linha(natureza="X"),
        _linha(tipo="Z"),
        _linha(selo="qualquer"),
        _linha()[:-1],
    ],
)
def test_linha_fora_do_formato_invalida_a_resposta_inteira(linha):
    with pytest.raises(RespostaInvalida):
        interpretar(_resposta(_linha(), linha), TEXTO, HOJE)


@pytest.mark.parametrize("resposta", ["", "não consegui", "{}", '"texto"', "[1,2", "[NaN]"])
def test_resposta_que_nao_e_uma_lista_json_e_invalida(resposta):
    with pytest.raises(RespostaInvalida):
        interpretar(resposta, TEXTO, HOJE)


def test_valor_copiado_com_sinal_negativo_vira_positivo():
    [item] = interpretar(_resposta(_linha(valor=-45.90)), TEXTO, HOJE)

    assert item.valor == Decimal("45.90")
    assert not item.receita


@pytest.mark.parametrize("campo", ["categoria", "selo"])
def test_null_em_categoria_ou_selo_vale_como_vazio(campo):
    [item] = interpretar(_resposta(_linha(**{campo: None})), TEXTO, HOJE)

    assert getattr(item, campo) in ("", None)


def test_linha_de_valor_zero_e_ignorada_sem_invalidar_as_outras():
    resposta = _resposta(_linha(descricao="Tarifa isenta", valor=0), _linha())

    assert [i.descricao for i in interpretar(resposta, TEXTO, HOJE)] == ["Mercado Central"]


def test_descricao_longa_e_cortada_em_500():
    [item] = interpretar(_resposta(_linha(descricao="a" * 900)), TEXTO, HOJE)

    assert len(item.descricao) == 500


@pytest.mark.parametrize(
    ("codigo", "selo"),
    [("P", Selo.PagamentoDeFatura), ("E", Selo.Estorno), ("T", Selo.Transferencia)],
)
def test_le_o_selo(codigo, selo):
    [item] = interpretar(_resposta(_linha(selo=codigo)), TEXTO, HOJE)

    assert item.selo is selo


def test_pagamento_de_fatura_ganha_o_selo_mesmo_se_o_modelo_esquecer():
    linha = _linha(descricao="Pagamento de fatura", valor=1250)

    [item] = interpretar(_resposta(linha), TEXTO, HOJE)

    assert item.selo is Selo.PagamentoDeFatura


def test_instrucao_da_fatura_fala_de_parcela():
    sistema = montar_sistema(Origem.Cartao, ["Lazer"], ["Salário"], HOJE)

    assert "parcela" in sistema.lower()
    assert "fatura de cartão" in sistema


def test_instrucao_lista_as_categorias_e_a_data_de_hoje():
    sistema = montar_sistema(Origem.Conta, ["Alimentação", "Lazer"], ["Salário"], HOJE)

    assert "Alimentação" in sistema
    assert "Salário" in sistema
    assert "2026-12-15" in sistema
    assert "extrato de conta" in sistema
