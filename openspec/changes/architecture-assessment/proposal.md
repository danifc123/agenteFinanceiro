# Proposal

> **RASCUNHO PARA APROVAÇÃO.** Esta mudança é uma **avaliação técnica**: não altera comportamento, código, testes, configs nem contrato da API. Por isso não traz `specs/` próprios. Cada fase listada em `tasks.md` vira, depois de aprovada, uma mudança OpenSpec independente, com seu `proposal.md`, `specs/` (Requirement/Scenario) e `tasks.md`. Nenhuma linha de produto deve ser mexida antes dessa aprovação (regra do `CLAUDE.md`).

## Why

O dono quer **vender o Finance Control para uma empresa de sistemas** (software house). Para a compradora, o valor está em conseguir **dar continuidade ao produto sem o autor original**: subir o sistema em um comando, entender onde cada regra mora, mudar com segurança e ter um processo (CI, tipos, testes, docs) que avise quando algo quebra. Hoje o autor é o único detentor desse conhecimento (risco de "bus factor 1").

O dono também pediu que o sistema siga as **regras e orientações da documentação oficial** de cada linguagem e biblioteca usada. Esta avaliação mapeia o sistema como ele é, confere cada tecnologia contra a documentação oficial atual (via Context7) e propõe uma arquitetura-alvo e um caminho de refatoração em fases pequenas e reversíveis.

## O que foi feito (somente leitura)

- Leitura de `CLAUDE.md`, `DEPLOY.md`, `render.yaml`, `netlify.toml`, `docker-compose.yml`, `Dockerfile`, `pyproject.toml`, `backend/app/**`, `backend/migrations/**`, `backend/tests/**`, `frontend/finance-control/**`, `openspec/**`.
- Medições: `ruff check` (passa), `ruff format --check` (**1 arquivo falha**), `pytest` (**1008 passando**, 2 min 45 s), `ng test` (**207 passando**, 18 arquivos de spec, ~8 s), contagem de linhas, contagem de imports, schema OpenAPI (26 caminhos, 44 operações).
- Conferência com a documentação oficial: FastAPI, SQLAlchemy, Pydantic, Alembic, pytest-asyncio, PyJWT, bcrypt, ruff, angular-eslint e Angular (rotas, DI, formulários, change detection). **Não verificados** (sem consulta feita): httpx, pypdf, Vitest, TypeScript, service worker/PWA em detalhe, mypy/pyright (só confirmado que existem na base do Context7). A tabela em `design.md` marca cada linha como *verificado* ou *não verificado*.

## Resumo executivo

**O que já está bom (fato verificado):** o backend tem camadas claras (`routers → services → repositories → models`), erros de domínio centralizados, configuração por `pydantic-settings`, migrations Alembic rodando na subida, segurança cuidadosa na parte de IA (cifra de chaves, SSRF, minimização de PDF), 1008 + 207 testes verdes e `ruff` limpo. O frontend é Angular 21 standalone, com signals, interceptor funcional, `strict` + `strictTemplates` ligados e telas novas lazy. **Não é um sistema para reescrever.**

**O que falta para vender (fato verificado):** o problema não é a estrutura de pastas, e sim as **garantias em volta do código**: não há CI, nem checagem de tipos no backend, nem lint no frontend, nem trava do contrato da API, nem lockfile do backend, nem teste contra PostgreSQL (produção), e as telas de receita/despesa (as mais usadas) não têm teste e são quase cópias.

### Recomendação (opinião fundamentada em `design.md`)

1. **Não reescrever e não adotar Clean/Hexagonal completo** para ~6,5 mil linhas de backend: custo alto, ganho baixo e curva de aprendizado maior para um time novo.
2. **Primeiro endurecer as camadas atuais (Opção A)**: CI com lint, formato, tipos e testes; trava do contrato OpenAPI; lockfile; lane de testes em PostgreSQL; cobertura medida; ESLint no frontend; testes das telas de lançamento. Isso entrega valor cedo e é o que o comprador mais vai exigir.
3. **Depois evoluir, módulo a módulo, para um monólito modular por domínio (Opção B)** com **portas e adaptadores apenas onde há I/O externo** (provedores de IA, relógio, limitador de uso). Cada módulo migra em um PR reversível, com regra de dependência verificada por ferramenta.
4. **Fronteira de transação única (Unit of Work)** só depois que houver teste em PostgreSQL, porque hoje cada repositório faz `commit()` por conta própria.
5. **Frontend**: manter pastas por feature; extrair camada de dados e tela de lançamento compartilhadas **depois** de escrever os testes das telas atuais; padronizar `OnPush` explícito, `inject()`, rotas lazy e ESLint.

### As 5 maiores lacunas para a venda

1. **Sem CI e sem portões de qualidade** (nenhum `.github/`; `ruff format --check` já falha em `backend/app/repositories/financeiro.py`).
2. **Sem tipagem estática no backend e sem lockfile** (há 23 `# type: ignore` em `backend/app`; `pyproject.toml` só tem limites `>=`; o `Dockerfile` roda `pip install .`, então o build não é reprodutível).
3. **Testes só em SQLite** (produção é PostgreSQL; o `CLAUDE.md` admite que cascata de FK não é exercitada) e **sem medição de cobertura**; telas de receita/despesa/home/login/registro/usuários/investimentos sem spec.
4. **Documentação de entrega ausente no momento da análise** (sem README raiz, guia de contribuição, ADRs, modelo de dados, `LICENSE`; outro agente está criando a documentação visual agora) e repositório com itens que não devem ir na venda (`Projeto2/ideia_saas_financeiro_conversa.pdf`, `.hintrc`).
5. **Premissa de instância única e operação mínima**: limitadores de uso em memória, migrations na subida do processo, tarefa de retenção no `lifespan`, log quase inexistente (só 2 módulos usam `logging`), senha Root padrão `Root@123` aceita sem recusa, sem runbook de backup/restore.

### Ordem das 3 primeiras fases

1. `add-quality-gates-ci`: CI, correção do formato, trava do contrato OpenAPI, lockfile do backend.
2. `add-static-typing-and-coverage`: mypy incremental, regras ruff adicionais, cobertura, ESLint no frontend.
3. `add-postgres-test-lane`: suíte de integração também em PostgreSQL, `PRAGMA foreign_keys` no SQLite, checagem de deriva das migrations.

(Em paralelo: `add-frontend-lancamentos-tests`, pré-requisito de qualquer unificação no frontend.)

### Decisões que dependem do dono

Listadas no fim de `design.md` (seção "Decisões do dono"): o que exatamente é vendido (código, SaaS, marca) e licença; modelo de implantação alvo (uma instância ou várias); dinheiro como número no JSON (contrato `v1` vs `v2`); onde guardar o token (localStorage vs cookie); idioma dos identificadores (hoje português); política de versões; o que sai do repositório antes da entrega.

## Impacto

- **Esta mudança:** só os três arquivos desta pasta. Nenhum arquivo existente foi alterado.
- **Mudanças futuras:** cada fase de `tasks.md`, aprovada individualmente. Nenhuma pode quebrar o contrato da API sem versionar (`/api/v2`), e todas começam por uma spec aprovada.

## Não inclui

- Alterar qualquer código, teste, config, CI, dependência, `CLAUDE.md` ou spec existente.
- Escrever `README.md` ou `docs/` (a documentação visual está a cargo de outro agente).
- Reescrita do produto, troca de framework ou de banco.
- Auditoria de licenças das dependências e varredura de vulnerabilidades (listadas como fase, **não medidas** aqui).
