"""Texto da resposta de pesquisa: sem links escritos pelo modelo e com o rodapé de aviso."""

from datetime import date

import pytest

from app.ia.pesquisa import montar_rodape, remover_links
from app.ia.provedor import FonteWeb


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Veja [o site](https://exemplo.com).", "Veja o site."),
        ("Veja ![gráfico](https://evil.example/p.png?d=1).", "Veja gráfico."),
        ("[a](https://x.com) e [b](http://y.com/p?q=1)", "a e b"),
        ("[clique](javascript:alert(1))", "clique"),
        ("Sem links aqui.", "Sem links aqui."),
        ("Texto [colchetes] e (parênteses) soltos.", "Texto [colchetes] e (parênteses) soltos."),
        ("Cita [1][ref]\n\n[ref]: https://x.com 'titulo'", "Cita [1][ref]"),
    ],
)
def test_remover_links_deixa_so_o_texto(entrada: str, esperado: str) -> None:
    assert remover_links(entrada).strip() == esperado


def test_rodape_traz_data_aviso_e_fontes_sem_links() -> None:
    fontes = (
        FonteWeb(titulo="bcb.gov.br", url="https://x.example/a"),
        FonteWeb(titulo="tesourodireto.com.br", url="https://x.example/b"),
    )

    rodape = montar_rodape(date(2026, 12, 15), fontes)

    assert "15/12/2026" in rodape
    assert "Informações da internet, podem estar desatualizadas ou incorretas" in rodape
    assert "confira na fonte" in rodape
    assert "Fontes: bcb.gov.br, tesourodireto.com.br" in rodape
    assert "https://" not in rodape


def test_rodape_sem_fontes_avisa_que_nao_foi_possivel_confirmar() -> None:
    rodape = montar_rodape(date(2026, 12, 15), ())

    assert "não foi possível confirmar" in rodape
    assert "Fontes:" not in rodape


def test_rodape_limpa_marcas_de_markdown_dos_titulos_das_fontes() -> None:
    fonte = FonteWeb(titulo="**Oferta** [aqui](x) <b>", url="https://x.example/a")

    rodape = montar_rodape(date(2026, 12, 15), (fonte,))

    linha = next(linha for linha in rodape.splitlines() if linha.startswith("Fontes:"))
    assert "*" not in linha
    assert "[" not in linha
    assert "<" not in linha
