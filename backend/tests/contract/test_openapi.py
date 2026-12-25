"""Trava do contrato da API: o OpenAPI gerado precisa ser igual ao arquivo versionado.

Mudar o contrato de propósito: `UPDATE_OPENAPI=1 python -m pytest tests/contract` e commitar o
`openapi.json` novo. A diferença aparece no PR para a revisão.
"""

import json
import os
from pathlib import Path

from app.main import create_app

SNAPSHOT = Path(__file__).with_name("openapi.json")
METODOS = {"get", "put", "post", "delete", "patch", "options", "head", "trace"}


def _gerar() -> str:
    return json.dumps(create_app().openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def test_contrato_da_api_nao_mudou_sem_atualizar_o_arquivo() -> None:
    atual = _gerar()
    if os.environ.get("UPDATE_OPENAPI") == "1":
        SNAPSHOT.write_text(atual, encoding="utf-8", newline="\n")
    assert SNAPSHOT.read_text(encoding="utf-8") == atual, (
        "O contrato OpenAPI mudou. Se foi de propósito, rode "
        "`UPDATE_OPENAPI=1 python -m pytest tests/contract` e commite tests/contract/openapi.json."
    )


def test_contrato_publicado_tem_as_rotas_conhecidas() -> None:
    caminhos = json.loads(SNAPSHOT.read_text(encoding="utf-8"))["paths"]
    operacoes = sum(1 for item in caminhos.values() for metodo in item if metodo in METODOS)

    assert (len(caminhos), operacoes) == (26, 44)
