"""Criptografia em repouso das chaves de API de IA dos usuários."""

from collections.abc import Sequence

from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from app.exceptions import ErroCriptografia

_MENSAGEM_FALHA = (
    "Não foi possível decifrar a chave de API guardada. Cadastre a configuração de IA novamente."
)


class CofreDeChaves:
    """Cifra e decifra segredos com uma lista de chaves Fernet.

    A primeira chave cifra; todas decifram, o que permite trocar a chave primária sem perder o que
    já foi guardado (rotação).
    """

    def __init__(self, chaves: Sequence[str]) -> None:
        if not chaves:
            raise ValueError("Informe ao menos uma chave de criptografia.")
        try:
            self._fernet = MultiFernet([Fernet(chave) for chave in chaves])
        except ValueError:
            # `from None`: a mensagem original não ecoa a chave, mas não arriscamos propagá-la.
            raise ValueError(
                "Chave de criptografia inválida: use uma chave Fernet (32 bytes em base64)."
            ) from None

    def cifrar(self, texto: str) -> str:
        """Devolve o token cifrado de `texto`, seguro para guardar no banco."""
        return self._fernet.encrypt(texto.encode()).decode()

    def decifrar(self, token: str) -> str:
        """Devolve o texto original de `token` ou levanta `ErroCriptografia` sem vazar dados."""
        try:
            return self._fernet.decrypt(token).decode()
        except (InvalidToken, TypeError):
            raise ErroCriptografia(_MENSAGEM_FALHA) from None

    def rotacionar(self, token: str) -> str:
        """Recifra `token` com a chave primária atual, mantendo o texto original."""
        try:
            return self._fernet.rotate(token).decode()
        except (InvalidToken, TypeError):
            raise ErroCriptografia(_MENSAGEM_FALHA) from None
