"""Erros de domínio. Os services os lançam e o handler da API os converte em resposta HTTP."""


class ErroDominio(Exception):  # noqa: N818
    status_code = 500

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem


class ErroNegocio(ErroDominio):
    status_code = 400


class NaoAutenticado(ErroDominio):
    status_code = 401


class NaoEncontrado(ErroDominio):
    status_code = 404


class Proibido(ErroDominio):
    status_code = 403
