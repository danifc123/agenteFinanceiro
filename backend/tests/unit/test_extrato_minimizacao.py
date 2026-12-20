import pytest

from app.ia.extrato_minimizacao import remover_identificacao


@pytest.mark.parametrize(
    ("original", "segredo"),
    [
        ("CPF: 123.456.789-09", "123.456.789-09"),
        ("documento 12345678909", "12345678909"),
        ("Pix enviado •••.456.789-••", "456.789"),
        ("Pix enviado ***.456.789-**", "456.789"),
        ("CNPJ 12.345.678/0001-95", "12.345.678/0001-95"),
        ("empresa 12345678000195", "12345678000195"),
        ("Agência: 0001", "0001"),
        ("Ag. 1234-5", "1234-5"),
        ("Conta: 98765-4", "98765-4"),
        ("C/C 1234567-8", "1234567-8"),
        ("Cartão 5555 4444 3333 2222", "3333"),
        ("Cartão 5555444433332222", "5555444433332222"),
        ("final **** 4321", "4321"),
        ("chave pix pessoa@exemplo.com", "pessoa@exemplo.com"),
    ],
)
def test_remove_dado_de_identificacao(original, segredo):
    assert segredo not in remover_identificacao(original, "Fulano de Tal")


@pytest.mark.parametrize(
    "titular", ["Ana Souza Lima", "ANA SOUZA LIMA", "ana  souza lima", "Ana Souza\nLima"]
)
def test_remove_o_nome_do_titular(titular):
    resultado = remover_identificacao(f"Extrato de {titular} em novembro", "Ana Souza Lima")

    assert "souza" not in resultado.lower()


def test_remove_o_nome_do_titular_escrito_sem_acento():
    assert "JOAO" not in remover_identificacao("Titular JOAO DA CONCEICAO", "João da Conceição")


@pytest.mark.parametrize(
    "linha",
    [
        "12/11 Mercado Central -45,90",
        "12 NOV Compra no débito 1.234,56",
        "2026-11-12 Loja X 3/10 100,00",
        "Banana Prata Hortifruti 12,30",
        "Conta de luz 189,90",
    ],
)
def test_nao_mexe_nas_movimentacoes(linha):
    assert remover_identificacao(linha, "Ana Souza") == linha
