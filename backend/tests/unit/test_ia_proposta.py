"""Extração e validação do bloco <plano> da resposta do modelo (spec do plano)."""

import json
from decimal import Decimal

import pytest

from app.ia.proposta import extrair_proposta
from app.models.enums import ObjetivoInvestimento, PerfilRisco

_VALIDO = {
    "nome": "Casa própria",
    "objetivo": "medio_prazo",
    "perfilRisco": "moderado",
    "prazoAnos": 10,
    "valorInicial": 5000,
    "aporteMensal": 800,
    "taxaAnual": 8,
}


def _bloco(**mudancas: object) -> str:
    dados = {**_VALIDO, **mudancas}
    dados = {chave: valor for chave, valor in dados.items() if valor is not ...}
    return f"<plano>{json.dumps(dados)}</plano>"


def test_deveria_extrair_a_proposta_valida_e_remover_o_bloco_do_texto() -> None:
    resultado = extrair_proposta(f"Aqui está a proposta.\n\n{_bloco()}")

    assert resultado.texto == "Aqui está a proposta."
    assert resultado.descartada is False
    proposta = resultado.proposta
    assert proposta is not None
    assert proposta.nome == "Casa própria"
    assert proposta.objetivo is ObjetivoInvestimento.MedioPrazo
    assert proposta.perfil_risco is PerfilRisco.Moderado
    assert proposta.prazo_anos == 10
    assert proposta.valor_inicial == Decimal("5000.00")
    assert proposta.aporte_mensal == Decimal("800.00")
    assert proposta.taxa_anual == Decimal("8.00")


@pytest.mark.parametrize(
    ("texto_objetivo", "objetivo"),
    [
        ("reserva_emergencia", ObjetivoInvestimento.ReservaEmergencia),
        ("medio_prazo", ObjetivoInvestimento.MedioPrazo),
        ("aposentadoria", ObjetivoInvestimento.AposentadoriaLongoPrazo),
    ],
)
def test_deveria_mapear_os_objetivos(texto_objetivo: str, objetivo: ObjetivoInvestimento) -> None:
    proposta = extrair_proposta(_bloco(objetivo=texto_objetivo)).proposta

    assert proposta is not None
    assert proposta.objetivo is objetivo


@pytest.mark.parametrize(
    ("texto_perfil", "perfil"),
    [
        ("conservador", PerfilRisco.Conservador),
        ("moderado", PerfilRisco.Moderado),
        ("agressivo", PerfilRisco.Agressivo),
    ],
)
def test_deveria_mapear_os_perfis_de_risco(texto_perfil: str, perfil: PerfilRisco) -> None:
    proposta = extrair_proposta(_bloco(perfilRisco=texto_perfil)).proposta

    assert proposta is not None
    assert proposta.perfil_risco is perfil


def test_nao_deveria_haver_proposta_nem_descarte_quando_nao_ha_bloco() -> None:
    resultado = extrair_proposta("Só texto, com R$ 10,00 de exemplo.")

    assert resultado.proposta is None
    assert resultado.descartada is False
    assert resultado.texto == "Só texto, com R$ 10,00 de exemplo."


def test_deveria_arredondar_valores_para_duas_casas() -> None:
    proposta = extrair_proposta(_bloco(aporteMensal=799.999, taxaAnual=7.5)).proposta

    assert proposta is not None
    assert proposta.aporte_mensal == Decimal("800.00")
    assert proposta.taxa_anual == Decimal("7.50")


def test_deveria_dar_nome_padrao_quando_o_nome_vem_em_branco() -> None:
    proposta = extrair_proposta(_bloco(nome="   ")).proposta

    assert proposta is not None
    assert proposta.nome == "Plano do assistente"


@pytest.mark.parametrize(
    "mudancas",
    [
        {"prazoAnos": 0},
        {"prazoAnos": 80},
        {"prazoAnos": 10.5},
        {"prazoAnos": "10"},
        {"prazoAnos": True},
        {"taxaAnual": 31},
        {"taxaAnual": -1},
        {"valorInicial": -1},
        {"aporteMensal": -50},
        {"valorInicial": 0, "aporteMensal": 0},
        {"valorInicial": 10**13},
        {"valorInicial": "5000"},
        {"objetivo": "ficar_rico"},
        {"perfilRisco": "ousado"},
        {"nome": "x" * 201},
        {"nome": 123},
        {"aporteMensal": ...},
        {"extra": "campo desconhecido"},
    ],
    ids=lambda m: ",".join(f"{k}" for k in m),
)
def test_deveria_descartar_a_proposta_invalida_mas_remover_o_bloco(mudancas: dict) -> None:
    resultado = extrair_proposta(f"Texto da resposta.\n{_bloco(**mudancas)}")

    assert resultado.proposta is None
    assert resultado.descartada is True
    assert resultado.texto == "Texto da resposta."


@pytest.mark.parametrize(
    "bloco",
    [
        "<plano>isto não é json</plano>",
        "<plano>[1, 2, 3]</plano>",
        '<plano>{"nome": "x", "prazoAnos": NaN}</plano>',
        "<plano></plano>",
    ],
    ids=["texto", "lista", "nan", "vazio"],
)
def test_deveria_descartar_bloco_que_nao_e_um_objeto_json_valido(bloco: str) -> None:
    resultado = extrair_proposta(f"Resposta.\n{bloco}")

    assert resultado.proposta is None
    assert resultado.descartada is True
    assert resultado.texto == "Resposta."


def test_deveria_descartar_quando_ha_dois_blocos() -> None:
    resultado = extrair_proposta(f"A.\n{_bloco()}\nB.\n{_bloco(nome='Outro')}")

    assert resultado.proposta is None
    assert resultado.descartada is True
    assert "<plano>" not in resultado.texto
    assert "A." in resultado.texto
    assert "B." in resultado.texto


def test_deveria_descartar_bloco_dentro_de_simulacao() -> None:
    resposta = f"Veja:\n<simulacao>Guardando mensalmente. {_bloco()}</simulacao>"

    resultado = extrair_proposta(resposta)

    assert resultado.proposta is None
    assert resultado.descartada is True
    assert "<plano>" not in resultado.texto
    assert "{" not in resultado.texto


@pytest.mark.parametrize(
    "resposta",
    [
        '<plano>{"nome": "x"',
        "texto </plano> solto",
        "texto <plano> sem fechar",
    ],
    ids=["sem_fechamento", "so_fechamento", "so_abertura"],
)
def test_deveria_descartar_marcacao_solta_sem_vazar_o_json(resposta: str) -> None:
    resultado = extrair_proposta(resposta)

    assert resultado.proposta is None
    assert resultado.descartada is True
    assert "plano>" not in resultado.texto
    assert '"nome"' not in resultado.texto


def test_deveria_aceitar_a_marcacao_em_maiusculas_e_com_quebras_de_linha() -> None:
    corpo = json.dumps(_VALIDO, indent=2)

    resultado = extrair_proposta(f"Texto.\n<PLANO>\n{corpo}\n</PLANO>")

    assert resultado.proposta is not None
    assert resultado.texto == "Texto."
