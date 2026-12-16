"""Leitura do texto de um PDF enviado pelo usuário. O arquivo é entrada não confiável.

Tudo acontece em memória: nada é gravado em disco e nenhum trecho do conteúdo entra em log ou em
mensagem de erro. A extração é síncrona e usa CPU; quem chama a roda fora do event loop.
"""

import io

from pypdf import PdfReader

from app.exceptions import ErroNegocio

MAXIMO_DE_BYTES = 5 * 1024 * 1024
MAXIMO_DE_PAGINAS = 20
MAXIMO_DE_CARACTERES = 120_000

ARQUIVO_GRANDE = "O arquivo passa de 5 MB. Envie o extrato de um período menor."
_NAO_E_PDF = "O arquivo enviado não é um PDF. Baixe o extrato ou a fatura em PDF e tente de novo."
_ILEGIVEL = "Não consegui ler esse PDF. Baixe o arquivo de novo no app do banco e tente outra vez."
_COM_SENHA = "Esse PDF está protegido por senha. Salve uma cópia sem senha e envie de novo."
_PAGINAS_DEMAIS = "O PDF tem mais de 20 páginas. Envie o extrato de um período menor."
_SEM_TEXTO = (
    "Não encontrei texto nesse PDF. PDF escaneado (foto) ainda não é aceito: baixe o extrato ou a "
    "fatura direto do app ou do site do banco."
)
_TEXTO_DEMAIS = "O PDF tem texto demais. Envie o extrato de um período menor."


def ler_texto(conteudo: bytes) -> str:
    """Devolve o texto de todas as páginas. Levanta ErroNegocio com o motivo da recusa."""
    if len(conteudo) > MAXIMO_DE_BYTES:
        raise ErroNegocio(ARQUIVO_GRANDE)
    if not conteudo.startswith(b"%PDF-"):
        raise ErroNegocio(_NAO_E_PDF)
    try:
        leitor = PdfReader(io.BytesIO(conteudo))
        # Alguns bancos criptografam só para restringir edição: a senha de abertura é vazia.
        if leitor.is_encrypted and not leitor.decrypt(""):
            raise ErroNegocio(_COM_SENHA)
        if len(leitor.pages) > MAXIMO_DE_PAGINAS:
            raise ErroNegocio(_PAGINAS_DEMAIS)
        partes: list[str] = []
        tamanho = 0
        for pagina in leitor.pages:
            parte = pagina.extract_text() or ""
            tamanho += len(parte)
            if tamanho > MAXIMO_DE_CARACTERES:
                raise ErroNegocio(_TEXTO_DEMAIS)
            partes.append(parte)
    except ErroNegocio:
        raise
    except Exception:
        # O parser levanta tipos variados com arquivo malformado; a causa pode citar o conteúdo.
        raise ErroNegocio(_ILEGIVEL) from None
    texto = "\n".join(partes).strip()
    if not texto:
        raise ErroNegocio(_SEM_TEXTO)
    return texto
