# ADR 0008 — Migrations e dados padrão aplicados na subida da API

- **Status:** aceita
- **Evidência:** `backend/app/bootstrap.py`, `main._ciclo_de_vida`, `backend/migrations/`, `CLAUDE.md`, `DEPLOY.md`

## Contexto
No plano gratuito do Render não há passo de release separado, e o banco legado (criado pelo EF Core)
precisava continuar funcionando sem intervenção manual.

## Decisão
No `lifespan`, a API roda `alembic upgrade head` (numa thread, porque o `env.py` abre seu próprio
loop) e semeia, de forma idempotente, categorias, carteiras modelo e o usuário Root. O Root só é
criado se não existir; a senha inicial vem de `ROOT_INITIAL_PASSWORD` e só vale na primeira subida.

## Consequências
- Um banco novo e o banco legado sobem com o mesmo comando; nada que já exista é alterado pelos seeds.
- `alembic --autogenerate` erra em `IntEnumColumn`: o arquivo gerado precisa de revisão (`CLAUDE.md`).
- A senha padrão do Root (definida em código) deve ser trocada por variável em produção; a API avisa no log.
