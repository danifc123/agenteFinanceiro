"""PDFs sintéticos para os testes. Nunca usar extrato ou fatura reais aqui."""

import io

from pypdf import PdfReader, PdfWriter


def _escapar(linha: str) -> bytes:
    bruto = linha.encode("cp1252")
    return bruto.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def criar_pdf(*paginas: list[str]) -> bytes:
    """PDF mínimo com uma página por lista de linhas (Helvetica, texto extraível)."""
    total = len(paginas)
    filhos = " ".join(f"{4 + 2 * i} 0 R" for i in range(total))
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {total} /Kids [{filhos}] >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    for indice, linhas in enumerate(paginas):
        conteudo = b"".join(
            b"BT /F1 10 Tf 40 %d Td (%s) Tj ET\n" % (800 - 14 * n, _escapar(linha))
            for n, linha in enumerate(linhas)
        )
        objetos.append(
            (
                "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                f"/Resources << /Font << /F1 3 0 R >> >> /Contents {5 + 2 * indice} 0 R >>"
            ).encode()
        )
        objetos.append(b"<< /Length %d >>\nstream\n%s\nendstream" % (len(conteudo), conteudo))
    saida = bytearray(b"%PDF-1.4\n")
    posicoes = []
    for numero, objeto in enumerate(objetos, start=1):
        posicoes.append(len(saida))
        saida += b"%d 0 obj\n%s\nendobj\n" % (numero, objeto)
    xref = len(saida)
    saida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    saida += b"".join(b"%010d 00000 n \n" % p for p in posicoes)
    saida += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objetos) + 1,
        xref,
    )
    return bytes(saida)


def proteger(pdf: bytes, senha: str) -> bytes:
    escritor = PdfWriter(clone_from=PdfReader(io.BytesIO(pdf)))
    escritor.encrypt(user_password=senha, owner_password="dono", algorithm="AES-256")
    saida = io.BytesIO()
    escritor.write(saida)
    return saida.getvalue()
