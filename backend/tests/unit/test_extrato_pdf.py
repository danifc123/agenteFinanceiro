import pytest

from app.exceptions import ErroNegocio
from app.ia.extrato_pdf import MAXIMO_DE_BYTES, MAXIMO_DE_PAGINAS, ler_texto
from tests.fakes.pdf import criar_pdf, proteger


def test_le_o_texto_de_todas_as_paginas():
    pdf = criar_pdf(["12/11 Mercado -45,90"], ["13/11 Salário 3.000,00"])

    texto = ler_texto(pdf)

    assert "Mercado -45,90" in texto
    assert "Salário 3.000,00" in texto


def test_recusa_arquivo_que_nao_e_pdf():
    with pytest.raises(ErroNegocio, match="não é um PDF"):
        ler_texto(b"data;valor\n12/11;45,90")


def test_recusa_pdf_corrompido():
    with pytest.raises(ErroNegocio, match="Não consegui ler"):
        ler_texto(b"%PDF-1.4\nisto nao tem estrutura nenhuma")


def test_recusa_arquivo_acima_do_tamanho_maximo():
    with pytest.raises(ErroNegocio, match="5 MB"):
        ler_texto(b"%PDF-" + b"0" * MAXIMO_DE_BYTES)


def test_recusa_pdf_com_paginas_demais():
    pdf = criar_pdf(*[["linha"]] * (MAXIMO_DE_PAGINAS + 1))

    with pytest.raises(ErroNegocio, match="20 páginas"):
        ler_texto(pdf)


def test_recusa_pdf_com_senha():
    with pytest.raises(ErroNegocio, match="senha"):
        ler_texto(proteger(criar_pdf(["12/11 Mercado -45,90"]), "1234"))


def test_le_pdf_criptografado_que_abre_sem_senha():
    assert "Mercado" in ler_texto(proteger(criar_pdf(["12/11 Mercado -45,90"]), ""))


def test_recusa_pdf_sem_texto():
    with pytest.raises(ErroNegocio, match="escaneado"):
        ler_texto(criar_pdf([]))
