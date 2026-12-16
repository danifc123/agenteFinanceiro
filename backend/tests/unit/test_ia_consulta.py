"""Pedido de busca do modelo: extração do bloco e recusa de consulta com dado do usuário."""

import json

import pytest

from app.ia.consulta import coletar_dados_privados, consulta_e_segura, extrair_pedido, sem_pedido

_CONTEXTO = json.dumps(
    {
        "periodo_detalhado": {"descricao": "últimos 3 meses"},
        "lancamentos": [
            {"descricao": "Clínica Dr. Souza", "categoria": "Saúde", "valor": "8450.00"},
            {"descricao": "mercado", "categoria": "Alimentação", "valor": "123.45"},
        ],
        "planos": [{"nome": "Casa da Praia"}],
    },
    ensure_ascii=False,
)
_DADOS = coletar_dados_privados(_CONTEXTO)


def test_extrai_a_consulta_do_bloco_unico() -> None:
    pedido = extrair_pedido(
        "<pesquisar>investimentos mais comuns entre jovens de 20 anos</pesquisar>"
    )

    assert pedido is not None
    assert pedido.consulta == "investimentos mais comuns entre jovens de 20 anos"


def test_sem_bloco_nao_ha_pedido() -> None:
    assert extrair_pedido("Resposta normal sobre Tesouro Selic.") is None


@pytest.mark.parametrize(
    "texto",
    [
        "<pesquisar>abc</pesquisar>",  # curta demais
        "<pesquisar>" + "a" * 201 + "</pesquisar>",
        "<pesquisar>linha um\nlinha dois</pesquisar>",
        "<pesquisar>taxa <b>selic</b> hoje</pesquisar>",
        "<pesquisar>taxa {{chave}} hoje</pesquisar>",
        "<pesquisar>rendimento de R$ 500 por mês</pesquisar>",
        "<pesquisar>rendimento de 10% ao ano</pesquisar>",
        "<pesquisar>taxa selic hoje",  # sem fechamento
        "<pesquisar>uma consulta</pesquisar><pesquisar>outra consulta</pesquisar>",
        "<pesquisar></pesquisar>",
    ],
)
def test_bloco_fora_do_formato_gera_pedido_invalido(texto: str) -> None:
    pedido = extrair_pedido(texto)

    assert pedido is not None
    assert pedido.consulta is None


def test_texto_fora_do_bloco_e_ignorado() -> None:
    pedido = extrair_pedido("Você gasta 123 no mercado. <pesquisar>taxa selic hoje</pesquisar> ok")

    assert pedido is not None
    assert pedido.consulta == "taxa selic hoje"


def test_sem_pedido_remove_o_marcador_e_o_bloco_do_texto() -> None:
    assert sem_pedido("Antes <pesquisar>taxa selic hoje</pesquisar> depois") == "Antes  depois"
    assert "<pesquisar>" not in sem_pedido("Sobrou <pesquisar> solto")


@pytest.mark.parametrize(
    "consulta",
    [
        "investimentos mais comuns entre jovens de 20 anos",
        "taxa selic hoje 2026",
        "tesouro direto renda fixa para iniciantes",
        "alimentação saudável e investimentos",  # categoria não é dado privado
    ],
)
def test_consulta_geral_e_segura(consulta: str) -> None:
    assert consulta_e_segura(consulta, _DADOS) is True


@pytest.mark.parametrize(
    "consulta",
    [
        "clinica dr. souza preços",  # descrição (sem acento e outra caixa)
        "CLÍNICA preços de consulta",
        "casa da praia financiamento",  # nome de plano
        "como investir 8450 por mês",  # valor do usuário
        "rendimento de 8.450,00",
        "gasto de 123,45 no mercado",
        "mercado de renda fixa",  # palavra da descrição
    ],
)
def test_consulta_com_dado_do_usuario_e_recusada(consulta: str) -> None:
    assert consulta_e_segura(consulta, _DADOS) is False


def test_numeros_pequenos_e_anos_nao_contam_como_dado_do_usuario() -> None:
    dados = coletar_dados_privados(
        json.dumps({"lancamentos": [{"descricao": "x", "valor": "2026.00"}, {"valor": "20.00"}]})
    )

    assert consulta_e_segura("jovens de 20 anos em 2026", dados) is True
