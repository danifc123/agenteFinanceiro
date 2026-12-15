"""Erros de domínio. Os services os lançam e o handler da API os converte em resposta HTTP."""

import math


class ErroDominio(Exception):  # noqa: N818
    status_code = 500

    def __init__(self, mensagem: str) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem

    @property
    def cabecalhos(self) -> dict[str, str]:
        """Cabeçalhos HTTP extras da resposta de erro (ex.: Retry-After)."""
        return {}


class ErroNegocio(ErroDominio):
    status_code = 400


class NaoAutenticado(ErroDominio):
    status_code = 401


class NaoEncontrado(ErroDominio):
    status_code = 404


class Proibido(ErroDominio):
    status_code = 403


class ErroCriptografia(ErroDominio):
    """Falha ao decifrar um segredo guardado; a mensagem nunca inclui o segredo nem o token."""

    status_code = 500


class IAIndisponivel(ErroDominio):
    """A IA está desligada neste ambiente (ex.: sem chave de criptografia configurada)."""

    status_code = 503

    def __init__(self, mensagem: str = "A IA está indisponível neste ambiente.") -> None:
        super().__init__(mensagem)


class LimiteExcedido(ErroDominio):
    """O usuário passou do limite de uso do sistema; informa quando tentar de novo."""

    status_code = 429

    def __init__(self, retry_after_segundos: float) -> None:
        self.retry_after_segundos = max(1, math.ceil(retry_after_segundos))
        unidade = "segundo" if self.retry_after_segundos == 1 else "segundos"
        super().__init__(
            f"Limite de uso atingido. Tente novamente em {self.retry_after_segundos} {unidade}."
        )

    @property
    def cabecalhos(self) -> dict[str, str]:
        return {"Retry-After": str(self.retry_after_segundos)}


class LimiteDePesquisas(ErroDominio):
    """O usuário usou todas as pesquisas na internet do dia (cada uma gasta a cota da chave)."""

    status_code = 429

    def __init__(self, maximo_por_dia: int) -> None:
        super().__init__(
            f"Você atingiu o limite de {maximo_por_dia} pesquisas na internet por dia. "
            "Pergunte sem a pesquisa ou tente de novo amanhã."
        )


class ChaveRecusada(ErroNegocio):
    """O provedor de IA recusou a chave de API do usuário; ele precisa atualizá-la."""

    def __init__(
        self,
        mensagem: str = (
            "O provedor de IA recusou a chave de API. "
            "Atualize a configuração de IA com uma chave válida."
        ),
    ) -> None:
        super().__init__(mensagem)


class LimiteDoProvedor(ErroDominio):
    """O provedor de IA informou que o limite de uso da conta do usuário foi atingido."""

    status_code = 502

    def __init__(
        self,
        mensagem: str = (
            "O provedor de IA informou que o limite de uso foi atingido. "
            "Tente novamente mais tarde ou verifique o plano da sua conta no provedor."
        ),
    ) -> None:
        super().__init__(mensagem)


class ProvedorIndisponivel(ErroDominio):
    """O provedor de IA não respondeu a tempo ou respondeu com erro de servidor."""

    status_code = 502

    def __init__(
        self,
        mensagem: str = (
            "O provedor de IA está indisponível ou não respondeu a tempo. "
            "Tente novamente em instantes."
        ),
    ) -> None:
        super().__init__(mensagem)


class ErroValidacao(ErroDominio):
    """Dado recusado por regra que depende do contexto (ex.: a data de hoje); responde 422."""

    status_code = 422
