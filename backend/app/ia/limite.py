"""Limite de uso por chave (usuário, e-mail...) em janela deslizante, em memória (um processo)."""

import time
from collections import deque
from collections.abc import Callable, Hashable

from app.exceptions import LimiteExcedido


class LimitadorDeUso:
    """Permite até `maximo` chamadas por chave (id do usuário, e-mail...) em cada `janela_segundos`.

    Estado em memória: com vários processos o limite efetivo é maior que o configurado (cada
    processo conta sozinho). Chamadas recusadas não consomem cota. Cada escopo (teste de chave,
    chat) usa a sua própria instância.
    """

    def __init__(
        self,
        *,
        maximo: int,
        janela_segundos: float,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        if maximo <= 0:
            raise ValueError(f"O máximo de chamadas deve ser maior que zero (recebido: {maximo}).")
        self._maximo = maximo
        self._janela = janela_segundos
        self._relogio = relogio
        self._chamadas: dict[Hashable, deque[float]] = {}

    @property
    def maximo(self) -> int:
        """Quantas chamadas cada chave pode fazer por janela."""
        return self._maximo

    def registrar(self, usuario_id: Hashable) -> None:
        """Conta uma chamada da chave ou levanta `LimiteExcedido` se o limite foi atingido."""
        agora = self._relogio()
        chamadas = self._chamadas.setdefault(usuario_id, deque())
        while chamadas and chamadas[0] <= agora - self._janela:
            chamadas.popleft()
        if len(chamadas) >= self._maximo:
            raise LimiteExcedido(retry_after_segundos=chamadas[0] + self._janela - agora)
        chamadas.append(agora)
