# ADR 0001 — Camadas router → service → repository → model

- **Status:** aceita (reconstruída a partir do código e do `CLAUDE.md`)
- **Evidência:** `backend/app/routers`, `services`, `repositories`, `models`, `schemas`, `dependencies.py`, `exceptions.py`, `backend/README.md`

## Contexto
A API substituiu um backend ASP.NET Core mantendo o mesmo contrato HTTP e o mesmo banco
(`backend/README.md`). Era preciso uma estrutura simples de testar, em que a regra de negócio não
dependesse do HTTP nem do SQL.

## Decisão
Quatro camadas com dependência só para baixo:
1. **router** — HTTP, status, `Depends`; nenhuma regra.
2. **service** — regras de negócio; lança `ErroDominio`.
3. **repository** — SQL e sessão; separado do service.
4. **model** — SQLAlchemy.

`schemas/` (Pydantic, JSON camelCase) ficam na borda e `dependencies.py` monta os services de cada
requisição (sessão, usuário logado, limitadores, "hoje"). Erros de domínio herdam de `ErroDominio`
e um único handler os transforma em `{"message": ...}` com o status da classe.

## Consequências
- Services e repositories recebem dependências por construtor, então os testes injetam fakes (provedor de IA falso, relógio fixo, limitador novo).
- Receitas e despesas compartilham um service e um router genéricos (`LancamentoService[T]`, `criar_router_lancamentos`), porque o contrato é idêntico.
- O custo é um pouco de cerimônia em rotas triviais.
