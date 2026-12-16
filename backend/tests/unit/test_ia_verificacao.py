"""Verificação de valores da resposta (D3 com a decisão A: valor solto vale se for calculado)."""

import pytest

from app.ia.verificacao import mensagem_de_divergencia, verificar_valores

VALORES = {
    "despesas_2026_12": "R$ 150,00",
    "receitas_2026_12": "R$ 1.234,56",
    "economizado_2026_11": "-R$ 50,00",
    "taxa_poupanca_2026_12": "8,00%",
    "total_despesas_periodo": "R$ 150,00",
    "meta_renda_mensal": "R$ 8.000,00",
}


def _verificar(resposta: str, pergunta: str = "quanto gastei?"):
    return verificar_valores(resposta, pergunta, VALORES)


def test_marcador_e_trocado_pelo_valor_calculado_pelo_servidor() -> None:
    resultado = _verificar("Você gastou {{despesas_2026_12}} neste mês.")

    assert resultado.aprovado
    assert resultado.texto == "Você gastou R$ 150,00 neste mês."
    assert resultado.chaves_usadas == ("despesas_2026_12",)
    assert resultado.divergentes == ()


@pytest.mark.parametrize(
    "resposta",
    [
        "Você gastou R$ 150,00 neste mês.",
        "Você gastou R$ 150 neste mês.",
        "Você gastou R$150,00 neste mês.",
        "Você gastou 150 reais neste mês.",
        "Você gastou 150,00 reais neste mês.",
    ],
)
def test_valor_solto_igual_a_um_calculado_e_aceito_em_qualquer_formato(resposta: str) -> None:
    resultado = _verificar(resposta)

    assert resultado.aprovado
    assert resultado.texto == resposta


@pytest.mark.parametrize(
    "resposta",
    [
        "Sua receita foi R$ 1.234,56.",
        "Sua receita foi R$1234,56.",
        "Sua receita foi 1.234,56 reais.",
        "Sua receita foi R$ 1234.56.",
    ],
)
def test_milhar_e_decimal_em_varios_formatos_sao_entendidos(resposta: str) -> None:
    assert _verificar(resposta).aprovado


def test_valor_divergente_bloqueia_e_informa_o_que_foi_citado() -> None:
    resultado = _verificar("Você gastou R$ 180,00 neste mês.")

    assert not resultado.aprovado
    assert resultado.divergentes == ("R$ 180,00",)


def test_mensagem_de_divergencia_exibe_os_valores_calculados_e_nao_o_texto_do_modelo() -> None:
    resultado = _verificar("Você gastou R$ 180,00 neste mês, que é {{despesas_2026_12}}.")

    mensagem = mensagem_de_divergencia(resultado, VALORES, ("despesas_2026_12", "receitas_2026_12"))

    assert "não consegui confirmar os números" in mensagem.lower()
    assert "R$ 150,00" in mensagem
    assert "R$ 1.234,56" in mensagem
    assert "R$ 180,00" in mensagem  # o valor citado que não confere é informado
    assert "neste mês, que é" not in mensagem  # o texto do modelo não é exibido


def test_mensagem_de_divergencia_nao_repete_chaves_nem_inventa_as_inexistentes() -> None:
    resultado = _verificar("R$ 180,00 e {{despesas_2026_12}}")

    mensagem = mensagem_de_divergencia(
        resultado, VALORES, ("despesas_2026_12", "despesas_2026_12", "nao_existe")
    )

    assert mensagem.count("R$ 150,00") == 1
    assert "nao_existe" not in mensagem


def test_valor_dentro_de_simulacao_nao_e_tratado_como_divergente_e_leva_rotulo() -> None:
    resultado = _verificar(
        "Se você poupar <simulacao>R$ 500,00 por mês, teria R$ 6.000,00</simulacao>."
    )

    assert resultado.aprovado
    assert "<simulacao>" not in resultado.texto
    assert "R$ 6.000,00" in resultado.texto
    assert "não são dados seus" in resultado.texto


def test_marcador_dentro_de_simulacao_tambem_e_substituido() -> None:
    resultado = _verificar("<simulacao>Com {{despesas_2026_12}} a menos por mês...</simulacao>")

    assert resultado.aprovado
    assert "R$ 150,00" in resultado.texto
    assert "{{" not in resultado.texto


def test_valor_da_propria_pergunta_e_aceito_fora_de_simulacao() -> None:
    resultado = _verificar("Poupando R$ 500,00 por mês você chega lá.", "e se eu poupar R$ 500?")

    assert resultado.aprovado


def test_valor_da_pergunta_nao_autoriza_outros_valores() -> None:
    resultado = _verificar("Poupando R$ 700,00 por mês.", "e se eu poupar R$ 500?")

    assert not resultado.aprovado


@pytest.mark.parametrize(
    ("resposta", "aprovada"),
    [
        ("Sua taxa de poupança é de 8%.", True),
        ("Sua taxa de poupança é de 8,00%.", True),
        ("Sua taxa de poupança é de 8 por cento.", True),
        ("Sua taxa de poupança é de {{taxa_poupanca_2026_12}}.", True),
        ("Sua taxa de poupança é de 12%.", True),
        ("Sua taxa de poupança é de 12,5 por cento.", True),
        ("Você pode começar com 100% em renda fixa.", True),  # percentual educativo
    ],
)
def test_percentuais_sao_verificados_separadamente_dos_valores_em_reais(
    resposta: str, aprovada: bool
) -> None:
    assert _verificar(resposta).aprovado is aprovada


def test_percentual_na_pergunta_e_aceito() -> None:
    assert _verificar("Com 10% ao ano o prazo cai.", "e se render 10% ao ano?").aprovado


def test_marcador_desconhecido_bloqueia_sem_inventar_valor() -> None:
    resultado = _verificar("Você gastou {{chave_que_nao_existe}}.")

    assert not resultado.aprovado
    assert resultado.desconhecidos == ("chave_que_nao_existe",)


@pytest.mark.parametrize(
    "resposta",
    [
        "Chaves soltas {{ aqui",
        "ou fechando }} sem abrir",
        "Simulação sem fim <simulacao>R$ 5,00",
        "Fecho solto </simulacao> sem abertura",
        "<simulacao>aninhada <simulacao>R$ 9,00</simulacao></simulacao>",
    ],
)
def test_marcacao_malformada_bloqueia_a_resposta(resposta: str) -> None:
    assert not _verificar(resposta).aprovado


@pytest.mark.parametrize(
    "resposta",
    [
        "Em 2026 você tem 35 anos e faltam 20 anos para os 55.",
        "Nos últimos 3 meses, no dia 15, foram 12 lançamentos.",
        "Resposta sem número nenhum.",
    ],
)
def test_datas_idades_e_contagens_nao_sao_valores_a_verificar(resposta: str) -> None:
    resultado = _verificar(resposta)

    assert resultado.aprovado
    assert resultado.texto == resposta


@pytest.mark.parametrize(
    "resposta",
    ["Falta R$ {{despesas_2026_12}} no mês.", "Você poupa {{taxa_poupanca_2026_12}}%."],
)
def test_prefixo_de_reais_ou_sinal_de_percentual_repetidos_ao_lado_do_marcador_sao_absorvidos(
    resposta: str,
) -> None:
    resultado = _verificar(resposta)

    assert resultado.aprovado
    assert "R$ R$" not in resultado.texto
    assert "%%" not in resultado.texto


def test_valor_negativo_calculado_aceita_a_citacao_pelo_modulo() -> None:
    # "faltaram R$ 50,00" é como se diz -R$ 50,00 em português; o sinal vem do texto.
    assert _verificar("Em novembro faltaram R$ 50,00.").aprovado
    assert _verificar("Em novembro o saldo foi {{economizado_2026_11}}.").aprovado


def test_valor_solto_so_e_aceito_se_for_o_valor_calculado_e_nao_um_parecido() -> None:
    assert not _verificar("Você gastou R$ 150,01.").aprovado
    assert not _verificar("Você gastou R$ 149,99.").aprovado


def test_varios_valores_um_divergente_basta_para_bloquear() -> None:
    resultado = _verificar("Gastou R$ 150,00 e recebeu R$ 999,00.")

    assert not resultado.aprovado
    assert resultado.divergentes == ("R$ 999,00",)


def test_resposta_vazia_do_modelo_nao_e_aprovada_como_resposta() -> None:
    assert not _verificar("   ").aprovado


def test_percentual_solto_nao_libera_valor_em_reais_inventado_na_mesma_resposta() -> None:
    resultado = _verificar("Coloque 100% em renda fixa. Você gastou R$ 987.654,32 este mês.")

    assert not resultado.aprovado
    assert resultado.divergentes == ("R$ 987.654,32",)
