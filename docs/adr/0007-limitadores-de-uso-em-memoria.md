# ADR 0007 — Limitadores de uso em memória, por processo

- **Status:** aceita, com limitação conhecida
- **Evidência:** `backend/app/ia/limite.py`, `dependencies.py` (`get_limitador_*`), `openspec/changes/harden-auth/proposal.md`

## Contexto
Login, chat, pesquisa, teste de chave, importação e exclusão de conta precisam de limite de uso, e o
deploy gratuito é uma única instância sem Redis.

## Decisão
`LimitadorDeUso`: janela deslizante em memória (`deque` por chave), uma instância por escopo
(`lru_cache`), com relógio injetável nos testes. Chamadas recusadas não consomem cota. O login conta
**toda** tentativa por e-mail, inclusive de contas que não existem, para não revelar quais existem.

## Consequências
- Com mais de um processo o limite efetivo é maior que o configurado, e reiniciar a API zera as contagens.
- Se o projeto escalar além de uma instância, o armazenamento precisa mudar (Redis ou tabela): **decisão a definir**.
