# Design — Avaliação de arquitetura

> **RASCUNHO PARA APROVAÇÃO.** Marcação: **[F]** = fato verificado com evidência (arquivo:linha ou comando); **[O]** = opinião/recomendação do avaliador; **[?]** = não verificado. Linhas citadas foram conferidas por arquivo individual em 2026-12-20, na branch `dev` (commit `bfaa6cc`). Mudou o código, mudam as linhas.

## 1. Mapa do sistema

```mermaid
flowchart LR
  subgraph Front["Frontend Angular 21 (Netlify/Vercel)"]
    UI["features/* (16 pastas de feature)"] --> SVC["services por feature + core/"]
  end
  SVC -- "HTTP /api (JWT Bearer)" --> R
  subgraph Back["Backend FastAPI (Render, Docker)"]
    R["routers/ (8)"] --> S["services/ (11)"]
    S --> Rp["repositories/ (10)"]
    Rp --> M["models/ (SQLAlchemy 2)"]
    S --> IA["ia/ (provedores, SSRF, cripto, limite, persona, extrato)"]
    D["dependencies.py (montagem + limitadores)"] -.injeta.-> R
    B["bootstrap.py (alembic upgrade + seeds)"] --> M
  end
  Rp --> PG[("PostgreSQL (Neon) / SQLite nos testes")]
  IA -- "HTTPS, chave do usuário" --> LLM["OpenAI / Anthropic / Google / genérico"]
```

**Tamanhos [F]** (`wc -l`): `backend/app` 6.470 linhas; `backend/tests` 10.506 linhas em 62 arquivos de teste; frontend `src/app` 4.169 linhas de `.ts` sem specs (24 arquivos de feature). Maiores arquivos de produção: `services/assistente.py` 286, `dependencies.py` 280, `ia/contexto.py` 273, `shared/markdown/markdown.ts` 427, `chat.component.ts` 327, `despesas-list.component.ts` 304, `receitas-list.component.ts` 302. **Nenhum arquivo é grande demais para um time novo ler** [O]; o problema é de fronteira e de garantias, não de tamanho.

## 2. Diagnóstico com evidências

### 2.1 Backend

| # | Achado | Evidência | Tipo | Gravidade p/ venda |
|---|---|---|---|---|
| B1 | Camadas existem e são respeitadas: routers só importam schemas/dependências/services; repositories só importam models (e `ErroNegocio`). | `grep "^from app"` por pasta; exceções: `routers/auth.py:7` importa `Usuario` (model), `routers/auth.py:15` importa `criar_token`, `routers/importacao.py:7-8` importa constantes de `ia/` | F | Baixa |
| B2 | **Cada repositório faz `commit()` dentro do método.** Não há fronteira de transação por requisição; operações que tocam 2 repositórios não são atômicas por construção (as que precisam, como exclusão de conta e importação, têm código/teste próprio). | `repositories/financeiro.py:24,29,34`; 23 chamadas `commit()` em `repositories/*.py` e `bootstrap.py:32`; `repositories/conta.py:34-36` e `meta.py:29-31` fazem `rollback` manual; teste `tests/integration/test_exclusao_conta_atomica.py` | F | **Média** |
| B3 | Pacote `ia/` mistura **infraestrutura externa** (adaptadores, SSRF, cripto) com **regra de aplicação**: `ia/retencao.py` importa `repositories` e `services`; `ia/contexto.py` importa `models` e `schemas`. `services/` importa 10+ módulos de `ia/`. Há dependência nos dois sentidos entre pacotes. | `ia/retencao.py:16-17`; `ia/contexto.py:19-21`; `grep "^from app.ia" services/*.py` | F | Média |
| B4 | `LimitadorDeUso` mora em `ia/limite.py` mas é usado por login (`services/usuario.py:7`) e exclusão de conta (`services/exclusao_conta.py:6`). Guarda estado **em memória do processo** (`ia/limite.py:30`). Não funciona com 2+ instâncias. | arquivos citados | F | Média (depende do modelo de implantação) |
| B5 | `ImportacaoService` monta models ORM (`Receita`/`Despesa`) e decide `datetime.combine(..., time.min, tzinfo=UTC)` dentro do service, em vez de usar `LancamentoService`/repositório. Regra de data duplicada (formulário vs importação). | `services/importacao.py:157-169, 195-196` | F | Média |
| B6 | **"Hoje" é calculado de 3 formas.** `get_hoje()` usa São Paulo (`dependencies.py:100-102`); `DashboardService.resumo_mensal` cai em `datetime.now(UTC)` quando `hoje` não vem (`services/financeiro.py:35`) e o router **não passa** `hoje` (`routers/financeiro.py:80`); importação usa meia-noite UTC. Mesma família do bug de data já corrigido no commit `bfaa6cc`. | linhas citadas | F | Média |
| B7 | Routers usam `# type: ignore[return-value]` para devolver models ORM onde o contrato é um schema. A documentação do FastAPI mostra `response_model=` (ou retorno tipado) e `-> Any` quando o tipo difere. | `routers/financeiro.py:43,47,59,…`; total de 23 `type: ignore` em `app/` | F | Baixa |
| B8 | **Sem checagem estática de tipos.** `mypy`/`pyright` não estão no `pyproject.toml` nem na venv; os `type: ignore[código]` sugerem que alguém espera um checador, mas nenhum roda. | `pyproject.toml`; `pip list` | F | **Alta** |
| B9 | `ruff` com `select = ["B","E","F","I","N","UP"]`. Há `# noqa: PLR0913`/`PLR2004` em 6 lugares, mas as regras `PLR` **não estão selecionadas**: os `noqa` são letra morta (a regra `RUF100` os detectaria). `ruff format --check` **falha em 1 arquivo**. | `pyproject.toml`; `dependencies.py:163`; `ia/consulta.py:60,105`; saída do `ruff format --check` (`app\repositories\financeiro.py`) | F | Baixa, mas CI falharia hoje |
| B10 | `except Exception` em 7 pontos. Nos de IA é deliberado e documentado (o texto do erro do provedor pode conter chave/extrato); revisar caso a caso, não é defeito. | `services/importacao.py:184-186`; `services/assistente.py:267,280`; `services/ia.py:135`; `ia/extrato_pdf.py:52`; `ia/retencao.py:48`; `repositories/conta.py:35` | F | Baixa |
| B11 | Tratamento de erros uniforme: `ErroDominio` com `status_code` vira `{"message": ...}`; 422 e `HTTPException` também ganham `message`. Bom padrão e coerente com os handlers da documentação do FastAPI. | `exceptions.py`; `main.py:33-53,105-107` | F | — |
| B12 | **Configuração**: `Settings` via `pydantic-settings`, `get_settings` com `@lru_cache` (igual ao exemplo oficial), `jwt_key` com `min_length=32`, `ia_chaves_criptografia` com `repr=False`. Mas `root_initial_password` tem padrão `Root@123` e `jwt_key` **aparece no `repr`** (o `CLAUDE.md` já registra). A API só **avisa** do Root padrão (`main.py:71-77`), não recusa subir. | `config.py:46,47,49`; `main.py:71-77` | F | Média |
| B13 | **Segurança**: JWT HS256 com `iss`/`aud`/`exp`/`sub` exigidos e algoritmo fixo (`security.py:49-56`); bcrypt; CORS por lista; chaves de IA cifradas (Fernet com rotação); proteção SSRF; PDFs tratados como entrada hostil. `allow_methods=["*"]`/`allow_headers=["*"]` é amplo (`main.py:102-103`). Sem cabeçalhos de segurança, sem log de auditoria, token de 60 min sem refresh. | arquivos citados | F | Baixa/Média |
| B14 | `bcrypt`: o código trunca a senha em 72 bytes (`security.py:16,78`) para manter compatibilidade com hashes do backend legado (EF Core). A documentação do `bcrypt` atual manda **erro** para >72 bytes (nunca trunca sozinho) e sugere pré-hash SHA-256+base64 para novas senhas. O truncamento manual é coerente com a compatibilidade, mas deve virar **ADR** (senhas longas diferindo após o byte 72 colidem). | `security.py`; docs do `bcrypt` (Context7) | F | Baixa |
| B15 | **Observabilidade mínima**: só `main.py` e `ia/retencao.py` usam `logging`. Sem request-id, sem log estruturado, sem métricas, `/health` não testa o banco. | `grep logging`; `main.py:124-126` | F | **Média/Alta** p/ operar |
| B16 | **Migrations**: Alembic com `env.py` assíncrono (padrão do cookbook), baseline `ff6730d876ff` + 4 revisões. Rodam **na subida do processo** (`bootstrap.py:25`, via `asyncio.to_thread`). Com 2+ instâncias isso vira corrida; o `CLAUDE.md` avisa que `--autogenerate` erra em `IntEnumColumn`. **Sem `naming_convention`** em `Base` (`models/base.py:12`), então constraints nascem com nome do banco e dificultam migrations futuras. | `bootstrap.py`; `migrations/env.py`; `models/base.py:12` | F | Média |
| B17 | Esquema legado: colunas `"Id"`, `"UsuarioId"` em PascalCase (herança do EF Core) e enums como inteiros (`IntEnumColumn`). Funciona, mas exige explicação (ADR/glossário) para um time novo. | `models/lancamento.py`; `models/base.py:16-30` | F | Baixa |
| B18 | `PlanoInvestimento.usuario_id` sem FK; SQLite de teste sem `PRAGMA foreign_keys`. Cascatas de FK não são exercitadas nos testes. | `CLAUDE.md` (armadilhas); `models/investimento.py` | F (declarado no projeto) / [?] sem rodar PG | **Média** |
| B19 | **Dinheiro**: `Decimal` no banco (`Numeric(18,2)`), mas serializado como **número JSON** (`float`) por `Decimal2` (`schemas/base.py:25`). Risco de arredondamento no cliente; o frontend soma com `number` (`despesas-list.component.ts:56`). Mudar exige versionar contrato. | arquivos citados | F | Média |
| B20 | **Dependências**: `pyproject.toml` só com `>=`; sem lockfile; `Dockerfile` roda `pip install .`. Versões instaladas hoje: FastAPI 0.168.1, Starlette 1.10.0, Pydantic 2.14.4, SQLAlchemy **2.1.10**, Alembic 1.20.1, pytest 9.2.0, pytest-asyncio 1.5.0, httpx 0.29.0, PyJWT 2.15.1, bcrypt 5.1.0, pypdf 7.4.0, ruff 0.17.7. Build de amanhã pode trazer outras versões. | `pyproject.toml`; `backend/Dockerfile:8-11`; `pip list` | F | **Alta** |
| B21 | **Testes**: 1008 passando; pirâmide razoável (unit/integration/e2e, fakes de provedor e PDF sintético). Banco isolado por cópia de arquivo SQLite; `dependency_overrides` e `httpx.ASGITransport` (padrões da documentação). **Não rodam em PostgreSQL**; **sem medição de cobertura**; tempo total 2 min 45 s. | `tests/conftest.py:62-93`; execução local | F | **Alta** |
| B22 | **CI**: não existe `.github/`. Deploy é por Render (`render.yaml`) e Netlify (`netlify.toml`), sem etapa de teste antes. | `ls` na raiz | F | **Alta** |
| B23 | Higiene do repositório: sem `.gitignore` na raiz (há em `backend/` e `frontend/finance-control/`), sem `LICENSE`, `Projeto2/ideia_saas_financeiro_conversa.pdf` e `.hintrc` versionados; `backend/.env` existe localmente e **não** está versionado (só `.env.example`). Nenhum segredo encontrado versionado nos arquivos lidos [limite: não varri o histórico git]. | `git ls-files` | F | Média |
| B24 | Documentação existente é boa em operação (`DEPLOY.md` 64 linhas, `backend/README.md` 373 linhas, 12 pastas em `openspec/changes` com proposal/design/tasks e `rastreabilidade.md`), mas **não há** visão geral na raiz, guia de contribuição, ADRs nem modelo de dados no momento da análise. | `ls` | F | Média |

### 2.2 Frontend

| # | Achado | Evidência | Tipo | Gravidade |
|---|---|---|---|---|
| F1 | **Despesas e receitas são quase cópias**: componentes de ~300 linhas (87 linhas de diferença após normalizar nomes), serviços com 29 linhas de diferença, templates HTML de 180 linhas cada, CSS de 595 e 537 linhas. A regra "tipo nulo = variável" está duplicada no front e no back. | `features/despesas/*`, `features/receitas/*` | F | **Alta** (manutenção) |
| F2 | **Telas sem teste**: despesas, receitas, home, login, registro, usuários, investimentos, planos, conectar-banco, esqueci-senha (0 specs). Os 207 testes cobrem chat, IA, meta, importação, mais, conta, markdown, máscara, data local. As telas centrais de dinheiro estão sem rede de segurança. | `find -name "*.spec.ts"`; `ng test`: 18 arquivos, 207 testes | F | **Alta** |
| F3 | **Sem lint** (sem ESLint/angular-eslint) e sem formatador em script (há `prettier` em devDependencies, sem script/CI). | `package.json` | F | Alta p/ venda |
| F4 | `ChangeDetectionStrategy.OnPush` declarado só em 2 componentes (`icon`, `markdown`). **Na v21 o padrão ainda é o antigo**; segundo a documentação, `OnPush` vira padrão na v22. Recomendação é declarar explicitamente agora (preparação, não desvio). | `grep ChangeDetection`; angular.dev (Context7) | F | Baixa |
| F5 | Zoneless: Angular 21 usa zoneless por padrão e o projeto não inclui `zone.js` nem provedor de zona; `app.config.ts` está coerente com isso. | `package.json`; `app.config.ts`; docs ("Zoneless is enabled by default in Angular v21+") | F | — |
| F6 | Mistura de estilos: 16 templates usam `@if/@for` (novo), mas 10 arquivos ainda importam `CommonModule`/`*ngIf`; `standalone: true` redundante nos componentes (padrão atual é standalone); `AuthService` usa **injeção por construtor** enquanto o guia de estilo oficial prefere `inject()`. | `auth.service.ts:29-32`; `login.component.ts:11` | F | Baixa |
| F7 | **Rotas**: chat, IA, meta e importar são lazy (`loadComponent`); home, receitas, despesas, usuários, investimentos, planos, mais, conta e conectar-banco são **eager** (imports no topo do `app.routes.ts`, linhas 5-12). Guarda de root compara `tipoUsuario === 1` (número mágico, `app.routes.ts:26`). | `app.routes.ts` | F | Baixa/Média |
| F8 | **Auth**: token e usuário em `localStorage` (`auth.service.ts:36,41,57-58,79-80`) — legível por qualquer XSS. Interceptor funcional correto e já trata 401 (`auth.interceptor.ts`). `catchError((err) => of(null))` engole o erro do login e deixa `err` sem uso (`auth.service.ts:60`). | arquivos citados | F | Média (decisão do dono) |
| F9 | `subscribe(` manual em 14 arquivos de feature; `takeUntilDestroyed` não é usado. Como `HttpClient` completa sozinho, o risco de vazamento é baixo; mesmo assim, padronizar (signals + `toSignal`/`resource`) reduz boilerplate de `loading/error`. | `grep` | F (contagem) / O (risco) | Baixa |
| F10 | Formulários: `FormBuilder` com campos nulos (`categoriaId: [null as string \| null]`) em vez de `fb.nonNullable`, `valor` como string no form e `number` no payload (conversão manual). | `despesas-list.component.ts:38-43` | F | Baixa |
| F11 | Build: `strict`, `strictTemplates`, `noImplicitReturns`, `noPropertyAccessFromIndexSignature` ligados (`tsconfig.json`); budgets configurados; PWA com `ngsw-config.json`; testes com `@angular/build:unit-test` (Vitest). Boa base. | `tsconfig.json`; `angular.json:33-42,68-69` | F | — |

### 2.3 Contrato da API (nota para as fases)

OpenAPI gerado por `create_app().openapi()`: **26 caminhos, 44 operações** [F]. Como a regra do dono é "não quebrar o contrato sem versionar", o primeiro portão automático deve ser um **teste de snapshot do OpenAPI** (alterar o contrato passa a exigir atualização consciente do snapshot).

## 3. Documentação oficial × projeto

Fonte: consulta ao Context7 em 2026-12-20. Observação de versão: o Context7 trouxe páginas de SQLAlchemy **2.0** (o projeto usa **2.1.10**), FastAPI com recursos "a partir de 0.121" (projeto: 0.168.1) e Angular com notas de v22 (projeto: ^21.2). Onde a página é de outra versão, está dito.

| Tecnologia | A documentação recomenda | O projeto | Situação |
|---|---|---|---|
| **FastAPI** — estrutura | `APIRouter` por módulo com `prefix`/`tags`, `dependencies.py`, `routers/` ("Bigger Applications") | `routers/*.py` com `APIRouter`, `dependencies.py` único de 280 linhas | Segue; `dependencies.py` cresce com cada serviço (dividir por módulo na Opção B) — *verificado* |
| FastAPI — configuração | `pydantic-settings` + `@lru_cache` em `get_settings` injetado com `Depends` | `config.py:77-80`, `SettingsDep` | Segue — *verificado* |
| FastAPI — ciclo de vida | `lifespan` (async context manager) | `main.py:80-91` | Segue — *verificado* |
| FastAPI — resposta | `response_model=` ou retorno tipado; `-> Any` quando o tipo difere | `# type: ignore[return-value]` (`routers/financeiro.py:43,47,59`) | **Desvia** — *verificado* |
| FastAPI — dependências com `yield` | sessão por requisição via `yield`; desde 0.121 existe `Depends(scope=...)` para controlar quando o código pós-`yield` roda | `database.py:31-34` abre sessão com `async with`; commit fica nos repositórios | Segue o padrão de sessão; **a fronteira de transação não está na dependência** — *verificado* (docs) |
| FastAPI — testes | `dependency_overrides` e `httpx.AsyncClient(transport=ASGITransport(app))` | `tests/conftest.py:81-93` | Segue — *verificado* |
| FastAPI — erros | `HTTPException` ou handlers próprios para exceções customizadas | handlers para `ErroDominio`, 422 e `HTTPException` (`main.py:105-107`) | Segue — *verificado* |
| **Pydantic v2** | `ConfigDict(from_attributes=True)`, `alias_generator=to_camel`, `Field` e validadores | `schemas/base.py:12` combina os três | Segue — *verificado*. Modo `strict` é opcional; não usado |
| **SQLAlchemy 2.x async** | `async_sessionmaker(expire_on_commit=False)`; `async with session.begin():` como fronteira de transação; carregar relações com `selectinload`/`joinedload` (sem lazy load implícito); `Mapped[]`/`mapped_column` | `database.py:25-28` com `expire_on_commit=False` ✓; `Mapped`/`mapped_column` ✓; `relationship(lazy="joined")` ✓ (`models/lancamento.py:38`); **`commit()` espalhado em repositórios** | Segue tipagem e sessão; **desvia** na fronteira de transação — *verificado* (docs 2.0; projeto em 2.1 — conferir notas de versão antes de migrar) |
| **Alembic** | `env.py` assíncrono por `async_engine_from_config` + `run_sync`; `naming_convention` no `MetaData`; `compare_type` opcional no autogenerate | `env.py` assíncrono ✓; **sem `naming_convention`** (`models/base.py:12`); `compare_type` não configurado | Segue o cookbook; **lacuna** na convenção de nomes — *verificado* |
| **pytest / pytest-asyncio 1.x** | `asyncio_mode="auto"` recomendado para projetos só asyncio; `asyncio_default_fixture_loop_scope` explícito (docs avisam que o padrão mudará) | `pyproject.toml`: `auto` e `function` | Segue — *verificado* |
| **PyJWT** | `algorithms=[...]` obrigatório no decode, `options={"require": [...]}`, `audience`/`issuer`; chave HS256 ≥ 256 bits (há `InsecureKeyLengthWarning` e `enforce_minimum_key_length`) | `security.py:49-56` com algoritmo fixo, `require`, `aud`, `iss`; `jwt_key` `min_length=32` (= 256 bits) | Segue — *verificado*. Opcional: `enforce_minimum_key_length` |
| **bcrypt 5.x** | senhas > 72 bytes dão `ValueError` (não truncam); pré-hash SHA-256+base64 como contorno | truncamento manual em 72 bytes por compatibilidade legada (`security.py:16,78`) | **Decisão consciente a documentar (ADR)** — *verificado* |
| **ruff** | escolher conjuntos de regras; `RUF100` detecta `noqa` sem efeito; `per-file-ignores` para testes | `select` = B,E,F,I,N,UP; `noqa: PLR…` sem a regra selecionada | **Desvia** (limpar) e pode ganhar `ASYNC`, `S`, `DTZ`, `PT`, `RUF`, `SIM` — *verificado* (mecanismo); quais regras valem a pena é [O] |
| **mypy / pyright** | verificador estático em CI | ausente | **Lacuna** — *parcialmente verificado* (existência e papel); configuração `strict` por módulo é [O] e deve ser conferida no momento da fase |
| httpx | `AsyncClient` com timeout explícito e `follow_redirects=False` quando relevante | `ia/cliente_seguro.py:53-61` usa `timeout` e `follow_redirects=False` | [?] não consultei a documentação; comportamento observado no código parece coerente |
| pypdf | ler PDF não confiável com limite de páginas/tamanho | `ia/extrato_pdf.py` (limites 5 MB/20 páginas na spec) | [?] não verificado na documentação |
| **Angular 21** — componentes | standalone (padrão), `input()`/`output()`, controle de fluxo `@if/@for`, `inject()` preferido sobre construtor (guia de estilo) | misto (ver F6) | **Parcial** — *verificado* |
| Angular — change detection | zoneless padrão na v21; `OnPush` padrão só na v22 | zoneless ✓; `OnPush` explícito em 2 componentes | Segue; declarar `OnPush` agora prepara a v22 — *verificado* |
| Angular — formulários | `FormBuilder.nonNullable` para controles não anuláveis | controles `null as string \| null` em `despesas-list.component.ts:38-43` | **Parcial** — *verificado* |
| Angular — rotas | `loadComponent`/`loadChildren` lazy; guards funcionais com `inject()`; `providers` por rota | guards funcionais ✓; metade das rotas eager | **Parcial** — *verificado* |
| Angular — HttpClient/interceptors | `provideHttpClient(withInterceptors([...]))` | `app.config.ts:16` | Segue — *verificado* |
| Angular — service worker/PWA | `provideServiceWorker` + `ngsw-config.json` | `app.config.ts:19-22`, `ngsw-config.json` | [?] presença conferida; política de cache/atualização não revisada contra a documentação |
| **Vitest** | runner de testes do Angular 21 (`@angular/build:unit-test`) | `angular.json:68-69`, 207 testes | [?] doc do Vitest não consultada; execução comprovada |
| **TypeScript strict** | `strict` | ligado, mais flags extras | Segue — [?] doc não consultada, config lida |
| **angular-eslint** | `ng add @angular-eslint/schematics`; flat config com `tsRecommended`, `templateRecommended`, `templateAccessibility` | ausente | **Lacuna** — *verificado* |

## 4. Opções de arquitetura-alvo

### Opção A — Manter as camadas atuais e endurecer

```
backend/app/
  routers/  services/  repositories/  models/  schemas/  ia/
  dependencies.py  security.py  config.py  database.py  exceptions.py
```

- **Regra de dependência:** `routers → services → repositories → models`; `schemas` na borda; `ia` só chamado por services. Verificada por `import-linter` (ou regra de `ruff` `TID`) [O].
- **Teste:** como hoje, mais lane PostgreSQL, mypy, cobertura mínima.
- **Custo/risco:** o menor. Quase nenhum import de teste muda.
- **Curva de aprendizado:** a menor (organização por camada técnica é a mais conhecida).
- **Limite:** à medida que o produto cresce, uma mudança num domínio toca 5 pastas; `dependencies.py` e `ia/` continuam inchando.

### Opção B — Monólito modular por domínio ("pastas por feature") + portas só onde há I/O externo  ← **recomendada, em etapas**

```
backend/app/
  core/            # config, database, security, errors, clock (relogio), rate_limit, logging
  modules/
    lancamentos/   # router.py service.py repository.py models.py schemas.py deps.py
    categorias/  usuarios/  investimentos/  metas/
    assistente/    # service, contexto, persona, proposta (regra de aplicação da IA)
    importacao/    # service, extrato_*, schemas
  integrations/
    ia/            # Protocol ProvedorIA (porta) + adaptadores openai/anthropic/google/generico, ssrf, cliente_seguro, cripto
  main.py          # monta app, inclui routers dos módulos
```

- **Regra de dependência:** `modules/X` pode usar `core` e `integrations`; **módulo não importa `service`/`repository` de outro módulo**, só uma interface pública (`__init__` com o que é exportado) ou eventos/funções explícitas; `core` não importa de `modules`. Verificada por `import-linter` em CI [O].
- **Portas e adaptadores só onde há I/O externo:** `ProvedorIA` (já é um contrato em `ia/provedor.py`), relógio (`Relogio.hoje()`), limitador de uso (hoje em memória; amanhã Redis/DB sem mexer nos services). Repositórios continuam concretos (SQLAlchemy), **sem** interfaces abstratas para tudo.
- **Transação:** uma sessão por requisição com fronteira única (Unit of Work simples via dependência que faz `async with session.begin()`); repositórios param de chamar `commit()`.
- **Teste:** por módulo (unit do service com repositório fake onde fizer sentido; integração pela API como hoje). Fakes de IA e PDF já existem (`tests/fakes/`).
- **Custo/risco:** médio-alto, mas fatiável. **Medida:** 52 dos 62 arquivos de teste importam de `app.*`; por linha de import: `app.ia` 49, `app.models` 19, `app.ia.adaptadores` 11, `app.repositories` 10, `app.services` 8, `app.schemas` 6. Mover pastas quebra esses imports; mitigação: *shims* de reexportação durante a transição e movimento de **um módulo por PR** [O].
- **Curva de aprendizado:** baixa para quem já conhece "feature folders" (FastAPI "Bigger Applications" usa exatamente a ideia de um módulo por router); o conceito de porta/adaptador aparece em **um** lugar (IA), não no projeto inteiro.

### Opção C — Clean/Hexagonal completo (domínio puro, casos de uso, portas para tudo)

- Entidades de domínio separadas dos models ORM, casos de uso, interfaces de repositório, mapeadores.
- **Custo/risco:** alto: reescreve os 11 services e 9 repositórios, duplica estruturas (entidade + model + schema), todos os 1008 testes tocados.
- **Curva:** alta para um time que espera um CRUD em FastAPI; **mais código para manter por funcionalidade**.
- **Veredito [O]:** engenharia excessiva para ~6,5 mil linhas, 12 tabelas e regras de negócio simples (soma mensal, validação de categoria, metas). Os pontos onde a inversão de dependência paga a conta (provedores de IA, relógio, limitador) já cabem na Opção B.

### Comparação

| Critério | A (endurecer) | **B (modular por domínio)** | C (hexagonal total) |
|---|---|---|---|
| Esforço total | P–M | M–G (em fatias) | G+ |
| Risco de regressão | baixo | médio, mitigável (1 módulo/PR, testes existentes) | alto |
| Aderência às docs oficiais (FastAPI "Bigger Applications", SQLAlchemy `session.begin`) | boa | **melhor** | neutra (docs não pedem) |
| Onboarding de time novo | muito fácil | fácil | difícil |
| Escala com novos domínios | limitada | boa | boa |
| Venda: sinal de maturidade | médio | **alto** | alto, mas custo de manutenção assusta |

**Recomendação [O]:** executar **A primeiro** (fases 1–5 de `tasks.md`), porque sem CI, tipos e teste em PostgreSQL qualquer movimentação de código é aposta; depois **B em fatias**, parando quando o ganho marginal cair (a decisão de parar é do dono). **C: não.**

### Frontend alvo

```
src/app/
  core/            # auth, interceptors, config, api client tipado, clock (data-local)
  shared/          # ui (icon, dialogs, máscara), markdown, util
  features/
    lancamentos/   # data-access (LancamentoApi<T>), lancamentos-page, lancamento-form (compartilhados)
      despesas/    # só o que difere (rótulos, categorias de despesa, fixa/variável)
      receitas/
    chat/ ia/ meta/ importar-extrato/ investimentos/ home/ ...
```

- **Camada de dados compartilhada:** um serviço genérico `LancamentoApi` parametrizado por recurso (`/despesas`, `/receitas`), espelhando `criar_router_lancamentos` do backend (`routers/financeiro.py`).
- **Tela de lançamento reutilizável:** componente de página + formulário recebem configuração (rótulos, categoria, mostrar "fixa/variável"); despesas/receitas viram wrappers finos.
- **Estado com signals** (já é o padrão do projeto): `signal`/`computed` locais; `resource`/`toSignal` para carga; sem NgRx (porte não justifica).
- **Padrões:** `ChangeDetectionStrategy.OnPush` explícito, `inject()`, `input()/output()`, `@if/@for`, `fb.nonNullable`, todas as rotas lazy, guards funcionais com constante de papel, ESLint (angular-eslint flat config) em CI.
- **Estratégia de testes:** (1) **caracterização** das telas atuais de despesa/receita antes de mexer; (2) testes do serviço genérico; (3) manter a unidade de teste por componente com Vitest; (4) um fluxo e2e mínimo (Playwright já foi usado manualmente, existe pasta `.playwright-mcp`) só se o comprador pedir — [O].

### Diagrama das fronteiras (alvo da Opção B)

```mermaid
flowchart TB
  subgraph modules
    L[lancamentos]:::m --> C[categorias]:::m
    A[assistente]:::m --> L
    A --> I[investimentos]:::m
    A --> ME[metas]:::m
    IM[importacao]:::m --> L
    IM --> C
    U[usuarios]:::m
  end
  modules --> core
  A --> P{{"Porta ProvedorIA"}}
  IM --> P
  P --> AD["integrations/ia: openai, anthropic, google, generico"]
  core["core: config, db/UoW, security, erros, relogio, limite, log"]
  classDef m fill:#eef,stroke:#446
```

Cruzamentos entre módulos acima são **por interface pública**, não por import de repositório.

## 5. Prontidão para entrega e venda

Legenda: ✅ existe, 🟡 parcial, ❌ ausente (no momento da análise).

| Item | Estado | Prioridade |
|---|---|---|
| CI com lint + formato + tipos + testes (back e front) | ❌ | **P0** |
| Trava do contrato OpenAPI (snapshot) | ❌ | **P0** |
| Lockfile/versões travadas do backend; política de atualização (Dependabot/Renovate) | ❌ (front tem `package-lock.json`) | **P0** |
| Tipagem estática do backend (mypy/pyright) | ❌ | **P0** |
| Testes em PostgreSQL + FK ativa + `alembic upgrade/downgrade` e checagem de deriva | ❌ | **P0** |
| Cobertura medida e piso mínimo | ❌ | P1 |
| Testes das telas de lançamento e das demais sem spec | ❌ | **P0** (pré-requisito da unificação) |
| ESLint/Prettier no frontend | ❌ | P1 |
| README raiz, guia de contribuição, comandos únicos (subir/testar/migrar) | 🟡 (`DEPLOY.md`, `backend/README.md`, `frontend/.../README.md`; documentação visual sendo criada por outro agente) | P1 |
| ADRs (camadas, IntEnum/PascalCase legado, truncamento bcrypt, SQLite nos testes, limitador em memória) | ❌ | P1 |
| Modelo de dados documentado (ER + dicionário) | ❌ | P1 |
| `.env.example` completo | ✅ | — |
| Gestão de segredos (recusar subir em produção com Root padrão; `jwt_key` fora do `repr`) | 🟡 | P1 |
| Logging estruturado + request-id + `/ready` que testa o banco | ❌ | P1 |
| Backup/restore e plano de recuperação (runbook) | ❌ (Neon tem recursos próprios; [?] não verificado) | P1 |
| Modelo de implantação multi-instância (limitador compartilhado, migrations como etapa de release) | ❌ | P2 (depende da decisão do dono) |
| Licenças das dependências (relatório) e `LICENSE` do produto | ❌ **não medido** | P1 |
| Varredura de vulnerabilidades (`pip-audit`, `npm audit`) | ❌ **não medido** | P1 |
| Higiene do repositório (`Projeto2/…pdf`, `.hintrc`, `.gitignore` raiz) | 🟡 | P1 |
| Convenção de idioma dos identificadores (hoje português) e glossário | 🟡 (documentado só em partes) | P2 (decisão do dono) |
| Acessibilidade (`templateAccessibility` do angular-eslint) | ❌ | P2 |

## 6. Rede de segurança de testes: o que protege e o que falta

- **Protege (fato):** API de ponta a ponta (login, lançamentos, IA, importação, exclusão de conta, retenção), adaptadores de IA, SSRF, minimização de PDF, chat no front, meta, importação no front.
- **Não protege (fato/limite):** comportamento em PostgreSQL; cascatas de FK; migrations em PostgreSQL; telas de lançamento/home/login/registro/usuários/investimentos; contrato OpenAPI como artefato; tipos; cobertura percentual (desconhecida).
- **Regra para as fases:** nenhuma fase que mova código começa antes de (a) CI verde, (b) snapshot do contrato, (c) lane PostgreSQL, e, no frontend, (d) specs de caracterização da tela que será mexida.

## 7. Riscos reais da refatoração

1. **Mover arquivos quebra imports de teste** (52/62 arquivos) e histórico de `git blame`; mitigação com shims e um módulo por PR; o histórico não vira garantia.
2. **Mudar a fronteira de transação** altera quando os dados ficam visíveis e como erros parciais se comportam; sem lane PostgreSQL pode passar nos testes e falhar em produção.
3. **Tipagem estrita** tende a revelar muitos erros de uma vez; por isso é incremental (baseline que não piora).
4. **Dinheiro como número JSON** só se corrige com contrato `v2` ou campo novo; é a única mudança que o cliente final sentiria.
5. **Tempo de teste** (2 min 45 s) já é alto para CI; lane PostgreSQL pode dobrar. Mitigar com paralelização (`pytest-xdist`, [?] não avaliado) ou marcar subconjunto.
6. **Nada aqui garante que a refatoração "dê certo"**: ela reduz risco de continuidade, não elimina. A venda ainda depende de decisões de negócio listadas abaixo.

## 8. Decisões do dono (bloqueiam ou mudam fases)

1. **DECIDIDO (2026-12-20): vende-se o código-fonte** para uma empresa de sistemas que dará continuidade ao produto. Consequências: licença/cessão de direitos para a compradora, repositório limpo (sem `Projeto2/…pdf`, `.hintrc`, segredos no histórico), auditoria de licenças das dependências antes da entrega, e a compradora opera a própria instância (o modelo de implantação, item 2, passa a ser dela; o que fica conosco é documentar o limite de uma instância ou entregar o suporte a várias). _Pergunta original:_ código-fonte, SaaS em operação, marca? Define `LICENSE`, cessão de direitos, e o que sai do repositório (`Projeto2/…pdf`, `.hintrc`, histórico de commits).
2. **Modelo de implantação alvo:** uma instância (hoje) ou várias? Se várias: limitador compartilhado (Redis/DB), migrations como etapa de release, tarefa de retenção fora do processo web.
3. **Dinheiro no JSON:** manter número (`v1`) ou passar a string/centavos em `/api/v2`?
4. **Token no `localStorage` vs cookie `HttpOnly`:** cookie exige mudanças de backend (CORS com credenciais, CSRF) — é mudança de comportamento e de segurança.
5. **Idioma dos identificadores:** manter português (documentar glossário) ou migrar para inglês (alto custo, benefício depende da compradora)?
6. **Política de versões:** quanto tempo manter Angular/Python/FastAPI fixados antes de atualizar; quem assume Dependabot/Renovate.
7. **Até onde ir na Opção B:** parar após `core` + 2 módulos, ou migrar todos.
8. **Recusar subir com senha Root padrão em produção** (mudança de comportamento; hoje só avisa).
