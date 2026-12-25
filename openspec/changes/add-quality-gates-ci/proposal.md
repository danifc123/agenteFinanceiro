# Proposal (rascunho para aprovação)

Fase 1 da avaliação `architecture-assessment`. Não muda nenhum comportamento do produto.

## Why

O projeto será vendido como código-fonte a uma empresa que dará continuidade a ele. Hoje:

- não existe CI: ninguém é avisado quando um teste quebra ou o código sai do formato (o `ruff format --check` já falha em `backend/app/repositories/financeiro.py`);
- o contrato da API (26 caminhos, 44 operações) não é protegido: um campo pode mudar sem ninguém perceber;
- o build do backend não é reprodutível: o `Dockerfile` roda `pip install .` com versões `>=`, então dois builds do mesmo commit podem instalar versões diferentes.

É a primeira coisa que um time novo verifica, e é a rede de segurança para todas as refatorações seguintes.

## What Changes

1. **CI no GitHub Actions** em todo PR e em pushes para `dev` e `main`: testes do backend, testes do frontend, `ruff check`, `ruff format --check` e build de produção do frontend.
2. **Formatação corrigida** no arquivo que falha hoje (só formatação).
3. **Trava do contrato da API**: um teste compara o OpenAPI gerado com um arquivo versionado; mudar o contrato passa a exigir atualizar esse arquivo de propósito.
4. **Dependências do backend travadas** em um arquivo de lock, usado pelo `Dockerfile`, com verificação no CI de que o lock está em dia com o `pyproject.toml`.
5. Documentar no README do backend como rodar cada verificação localmente.

## Fora desta mudança

Checagem de tipos, cobertura, ESLint, testes em PostgreSQL, mover código, limpar o repositório (`.hintrc`, `Projeto2/`) e mudar a API. Cada um é uma fase própria.

## Impacto

- Nenhum arquivo de produto muda de comportamento; só formatação de um arquivo, `Dockerfile` e arquivos novos (workflow, snapshot, lock).
- A proteção de branch (exigir CI verde na `main`/`dev`) é configuração no GitHub e fica com o dono.
- Render continua com deploy manual e usa o mesmo `Dockerfile`: o primeiro deploy depois desta fase instala as versões do lock.
