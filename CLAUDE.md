# Finance Control (Produto2)

Controle de receitas e despesas com API em FastAPI e frontend Angular.

## Arquitetura (backend/app)
Camadas: `routers/` -> `services/` -> `repositories/` -> `models/`, com `schemas/` (Pydantic) na borda e
montagem das dependências em `dependencies.py`. Repository separado do service. Erros de domínio
herdam de `ErroDominio` e viram `{"message": ...}` com o status da classe.
Frontend: `frontend/finance-control`, uma pasta por tela em `src/app/features/` (Angular 21, Vitest).

## Testes
`cd backend; .\.venv\Scripts\python.exe -m pytest` (718 passando em 2026-12-14). Use `py -3.13` para criar a venv:
o `python` do PATH é o atalho da Microsoft Store.

## Armadilhas já confirmadas
- `get_usuario_atual` decodifica o JWT e consulta o banco (token de usuário apagado dá 401), mas `tipo_usuario` vem do token.
- Login tem limite de 10 tentativas/min por e-mail (`get_limitador_login`, em memória); testes usam limitador novo no fixture `api`.
- `PlanoInvestimento.usuario_id` não tem FK: apagar o usuário não apaga os planos.
- Não há `PRAGMA foreign_keys` nos testes SQLite, então cascata de FK não é exercitada (inferido); valide no PostgreSQL.
- `alembic --autogenerate` erra em `IntEnumColumn`: revise o arquivo antes de aplicar.
- `Settings.jwt_key` aparece no `repr`; `root_initial_password` tem padrão `Root@123`. Defina em produção.
- Banco local: `docker compose up -d` (Postgres + pgvector em 127.0.0.1:5434).

## Fluxo
Branches `main` (produção) e `dev` (dia a dia); nunca commitar na `main`. Commits em inglês, Conventional Commits.
Mudança de comportamento começa por spec aprovada em `openspec/`.
