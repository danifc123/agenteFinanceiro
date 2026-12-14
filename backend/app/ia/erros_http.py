"""Tradução de respostas HTTP de provedores de IA em erros de domínio (comum a todos)."""

from http import HTTPStatus

import httpx

from app.exceptions import ChaveRecusada, ErroNegocio, LimiteDoProvedor, ProvedorIndisponivel

_STATUS_CHAVE_RECUSADA = {HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN}
# 402: crédito pré-pago esgotado (Google); para o usuário é o mesmo que atingir o limite.
_STATUS_LIMITE_OU_CREDITO = {HTTPStatus.TOO_MANY_REQUESTS, HTTPStatus.PAYMENT_REQUIRED}
_STATUS_PEDIDO_RECUSADO = {
    HTTPStatus.BAD_REQUEST,
    HTTPStatus.NOT_FOUND,
    HTTPStatus.UNPROCESSABLE_ENTITY,
}
_MENSAGEM_PEDIDO_RECUSADO = (
    "O provedor de IA recusou o pedido. Confira se o modelo informado existe nesse provedor."
)


def verificar_resposta(resposta: httpx.Response) -> None:
    """Levanta o erro de domínio correspondente se a resposta não for de sucesso (2xx).

    O corpo da resposta nunca entra na mensagem: ele pode ecoar dados da requisição, e a chave
    viaja nos cabeçalhos dela.
    """
    if resposta.is_success:
        return
    status = resposta.status_code
    if status in _STATUS_CHAVE_RECUSADA:
        raise ChaveRecusada
    if status in _STATUS_LIMITE_OU_CREDITO:
        raise LimiteDoProvedor
    if status in _STATUS_PEDIDO_RECUSADO:
        raise ErroNegocio(_MENSAGEM_PEDIDO_RECUSADO)
    raise ProvedorIndisponivel
