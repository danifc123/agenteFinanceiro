"""Autenticação e isolamento da meta entre usuários (spec retirement-goal)."""

from datetime import date

import httpx
import pytest
from fastapi import FastAPI

from app.dependencies import get_hoje

_ROTA = "/api/meta-aposentadoria"


@pytest.fixture(autouse=True)
def hoje_fixo(api: FastAPI) -> None:
    api.dependency_overrides[get_hoje] = lambda: date(2026, 12, 14)


def _corpo(**extras: object) -> dict[str, object]:
    base: dict[str, object] = {
        "dataNascimento": "1991-06-01",
        "idadeDesejada": 55,
        "rendaMensalDesejada": 8000.00,
    }
    return {**base, **extras}


@pytest.mark.parametrize("metodo", ["POST", "GET", "PUT", "DELETE"])
async def test_sem_token_responde_401_e_nada_e_guardado(
    client: httpx.AsyncClient, ana: dict, metodo: str
) -> None:
    corpo = _corpo() if metodo in {"POST", "PUT"} else None

    resposta = await client.request(metodo, _ROTA, json=corpo)

    assert resposta.status_code == 401
    assert (await client.get(_ROTA, headers=ana["headers"])).status_code == 404


async def test_usuario_nunca_enxerga_altera_nem_apaga_a_meta_de_outro(
    client: httpx.AsyncClient, ana: dict, bruno: dict
) -> None:
    await client.post(_ROTA, json=_corpo(), headers=ana["headers"])

    consulta = await client.get(_ROTA, headers=bruno["headers"])
    alteracao = await client.put(
        _ROTA, json=_corpo(rendaMensalDesejada=1.0), headers=bruno["headers"]
    )
    remocao = await client.delete(_ROTA, headers=bruno["headers"])

    assert consulta.status_code == 404
    assert alteracao.status_code == 404
    assert remocao.status_code == 404
    da_ana = (await client.get(_ROTA, headers=ana["headers"])).json()
    assert da_ana["rendaMensalDesejada"] == 8000.0


async def test_cada_usuario_tem_a_sua_meta_sem_misturar(
    client: httpx.AsyncClient, ana: dict, bruno: dict
) -> None:
    await client.post(_ROTA, json=_corpo(idadeDesejada=55), headers=ana["headers"])
    await client.post(
        _ROTA,
        json=_corpo(idadeDesejada=60, dataNascimento="1985-01-10"),
        headers=bruno["headers"],
    )

    assert (await client.get(_ROTA, headers=ana["headers"])).json()["idadeDesejada"] == 55
    assert (await client.get(_ROTA, headers=bruno["headers"])).json()["idadeDesejada"] == 60

    await client.delete(_ROTA, headers=ana["headers"])
    assert (await client.get(_ROTA, headers=bruno["headers"])).status_code == 200
