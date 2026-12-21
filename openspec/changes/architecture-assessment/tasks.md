# Tasks

> **RASCUNHO PARA APROVAÇÃO.** Nada aqui foi executado. Esta mudança (`architecture-assessment`) só entrega os 3 documentos; as tarefas abaixo são o **plano**. Cada fase é, depois de aprovada, uma mudança OpenSpec própria (`openspec/changes/<nome>/` com `proposal.md`, `specs/` com Requirement/Scenario, `tasks.md`) e **só então** vira código. Fases **independentes e reversíveis**: cada uma entra num PR que pode ser revertido sozinho. **Nenhuma fase quebra o contrato da API**; mudança de contrato só em `/api/v2`, com decisão do dono.
>
> Esforço: **P** ≈ até 2 dias, **M** ≈ 3–7 dias, **G** ≈ mais de 1 semana (estimativas do avaliador, sem calibração com o autor). Risco: **B**aixo / **M**édio / **A**lto.
> Regra do projeto: commits em inglês, Conventional Commits, na `dev`; nunca na `main`.

## Fase 0 — Esta avaliação

- [x] 0.1 Mapear backend, frontend, deploy e openspec (somente leitura).
- [x] 0.2 Medir: `ruff check` ok; `ruff format --check` falha em 1 arquivo; `pytest` 1008 ok; `ng test` 207 ok; OpenAPI 26 caminhos/44 operações.
- [x] 0.3 Conferir contra a documentação oficial (Context7) e marcar o que não foi verificado.
- [x] 0.4 Escrever `proposal.md`, `design.md`, `tasks.md` (rascunho).
- [ ] 0.5 **Dono revisa e aprova** (ou ajusta) a recomendação e responde às decisões da seção 8 de `design.md`.
- [ ] 0.6 Uma fase por vez vira mudança OpenSpec aprovada antes de qualquer código.

---

## Bloco 1 — Rede de segurança (nenhum código de produto muda de lugar)

### Fase 1 — `add-quality-gates-ci`  ·  Esforço **P**  ·  Risco **B**

**Por quê:** não há CI; o `ruff format --check` já falharia; o contrato da API não é protegido; o build do backend não é reprodutível. É o que a compradora verifica primeiro.

**Requisitos (para a spec da fase):**
- O repositório SHALL ter um pipeline de CI que rode, em todo PR e em `dev`/`main`, os testes do backend, os testes do frontend, `ruff check`, `ruff format --check` e o build de produção do frontend.
  - *Cenário:* PR com arquivo Python fora do formato → CI falha com a mensagem do ruff.
- O contrato OpenAPI SHALL ser congelado por teste de snapshot.
  - *Cenário:* alterar um campo de resposta sem atualizar o snapshot → teste falha; atualizar o snapshot exige commit explícito.
- O backend SHALL ter dependências travadas (lockfile) usadas no `Dockerfile`.
  - *Cenário:* dois builds do mesmo commit instalam as mesmas versões.

**Tarefas**
- [ ] 1.1 Rodar `ruff format` no arquivo que falha (`backend/app/repositories/financeiro.py`) e conferir `git diff` só de formatação.
- [ ] 1.2 Criar `.github/workflows/ci.yml` (jobs `backend` e `frontend`; cache de pip/npm; versões Python 3.13 e Node 22, como no `Dockerfile` e `netlify.toml`).
- [ ] 1.3 Teste de snapshot do OpenAPI (`create_app().openapi()` → `tests/contract/openapi.json`), com comando documentado para regenerar.
- [ ] 1.4 Gerar lockfile do backend (ferramenta a decidir na spec: `uv lock` ou `pip-compile`; **[?] não avaliado aqui**) e usá-lo no `Dockerfile`/CI; manter `pyproject.toml` com limites.
- [ ] 1.5 `.gitignore` na raiz; checar `git ls-files` por arquivos que não pertencem ao produto (`.hintrc`, `Projeto2/…pdf`) — **a remoção depende da decisão do dono**.
- [ ] 1.6 Proteção de branch `main`/`dev` exigindo CI verde (configuração no GitHub; o dono aplica).

**Pronto quando:** PR de teste com formato errado e PR com mudança de contrato falham no CI; PR limpo passa; `docker build` usa versões do lockfile.
**Testes que protegem:** os 1008 do backend, os 207 do frontend, o snapshot novo.
**Reverter:** apagar o workflow e o teste de snapshot; nada mais depende deles.

### Fase 2 — `add-static-typing-and-coverage`  ·  Esforço **M**  ·  Risco **B**

**Por quê:** 23 `# type: ignore` e nenhum verificador rodando; regras `noqa: PLR…` sem a regra ativa; sem lint no frontend; cobertura desconhecida.

**Requisitos**
- O backend SHALL passar por verificador estático de tipos no CI, com baseline que **não pode piorar**.
  - *Cenário:* nova função sem anotação em módulo marcado estrito → CI falha.
- O frontend SHALL ter ESLint (angular-eslint, flat config com regras de TS, template e acessibilidade) e Prettier verificado no CI.
- O CI SHALL publicar a cobertura de backend e frontend e falhar se cair abaixo do piso inicial (piso = valor medido na fase, sem meta inventada).

**Tarefas**
- [ ] 2.1 Medir cobertura atual (pytest-cov / cobertura do Vitest); registrar os números reais como piso.
- [ ] 2.2 Adotar mypy **ou** pyright (escolha na spec; **[?] configuração não verificada**) em modo gradual: estrito em `security.py`, `config.py`, `exceptions.py`, `services/`; permissivo no resto; corrigir ou justificar cada `type: ignore`.
- [ ] 2.3 Trocar `# type: ignore[return-value]` nos routers por `response_model=`/retorno tipado (docs do FastAPI) **sem mudar o JSON** (o snapshot da fase 1 prova).
- [ ] 2.4 Ampliar o ruff: `RUF100`, e avaliar `ASYNC`, `DTZ`, `PT`, `SIM`, `S` (com `per-file-ignores` para `tests/**`); decidir entre ativar `PLR` ou remover os `noqa: PLR…` mortos.
- [ ] 2.5 `ng add @angular-eslint/schematics` (flat config com `tsRecommended`, `templateRecommended`, `templateAccessibility`); corrigir ou suprimir com justificativa; script `lint` e `format:check` no `package.json`.
- [ ] 2.6 Jobs de lint/tipos/cobertura no CI.

**Pronto quando:** CI roda tipos + lint + cobertura nos dois lados; contagem de `type: ignore` não aumenta; zero `noqa` morto.
**Testes que protegem:** suíte atual + snapshot OpenAPI.
**Reverter:** remover jobs e config; código só ganha anotações (compatível).

### Fase 3 — `add-postgres-test-lane`  ·  Esforço **M**  ·  Risco **M**

**Por quê:** produção é PostgreSQL; os testes usam SQLite sem `PRAGMA foreign_keys`. O `CLAUDE.md` já admite que cascatas não são exercitadas. É pré-requisito para mexer em transações.

**Requisitos**
- A suíte de integração SHALL poder rodar também contra PostgreSQL (serviço no CI e `docker compose` local).
  - *Cenário:* excluir um usuário apaga suas receitas/despesas por cascata no PostgreSQL; para `PlanoInvestimento` (sem FK) o comportamento atual fica **documentado e testado**, não mudado.
- As migrations SHALL ser verificadas de ponta a ponta (`upgrade head` em banco vazio; `downgrade` onde existir) e contra deriva entre models e schema.
  - *Cenário:* alterar um model sem criar migration → CI falha. (Comando `alembic check`: **confirmar** na versão 1.20 antes de adotar.)
- `Base.metadata` SHALL ganhar `naming_convention` (docs do Alembic) **somente por migration que renomeia constraints de forma segura** ou ficar como ADR se o risco no banco legado for alto.

**Tarefas**
- [ ] 3.1 Parametrizar `tests/conftest.py` por `TEST_DATABASE_URL` (padrão SQLite; lane PostgreSQL por marcador/variável); isolamento por schema ou transação.
- [ ] 3.2 Ligar `PRAGMA foreign_keys=ON` na lane SQLite e corrigir o que revelar (registrar achados; **não** mudar comportamento sem spec).
- [ ] 3.3 Serviço `postgres` (imagem já usada em `docker-compose.yml`) no job de CI; medir tempo e decidir paralelização (**[?] `pytest-xdist` não avaliado**).
- [ ] 3.4 Teste de migrations (vazio → head; banco "legado" com baseline carimbado).
- [ ] 3.5 ADR: `naming_convention` agora ou depois.

**Pronto quando:** CI executa os 1008 testes em SQLite **e** a suíte de integração em PostgreSQL; lista escrita de diferenças encontradas entre os dois bancos.
**Risco real:** pode revelar bugs latentes (é o objetivo). Corrigir cada um vira mudança própria.
**Reverter:** desligar a lane no CI; fixtures continuam compatíveis com SQLite.

### Fase 4 — `add-frontend-lancamentos-tests`  ·  Esforço **M**  ·  Risco **B**  ·  (pode correr em paralelo às fases 2–3)

**Por quê:** despesas, receitas, home, login, registro, usuários, investimentos têm 0 specs; são as telas que mais mexem com dinheiro e as que serão unificadas.

**Requisitos**
- Os fluxos de listar, filtrar por período/tipo, criar, editar, excluir e criar categoria SHALL ter testes de caracterização para receitas e despesas **descrevendo o comportamento atual**.
  - *Cenário:* criar despesa sem data usa a data local do usuário (regra do commit `bfaa6cc`).
  - *Cenário:* lançamento sem tipo conta como variável.
- Login, registro, guard de autenticação e guard de root SHALL ter testes.

**Tarefas**
- [ ] 4.1 Specs de `DespesasListComponent` e `ReceitasListComponent` (Vitest + `HttpTestingController`): carga, totais (`computed`), filtros, modal, validação, exclusão com confirmação.
- [ ] 4.2 Specs dos serviços `DespesaService`/`ReceitaService`.
- [ ] 4.3 Specs de login/registro/`AuthService`/interceptor (401 com e sem token) e dos guards.
- [ ] 4.4 Specs mínimas de home e investimentos (carregar e renderizar totais).
- [ ] 4.5 Registrar cobertura do frontend como piso (liga com 2.1).

**Pronto quando:** as telas listadas têm specs verdes; nenhuma alteração em código de produção (só `*.spec.ts`).
**Reverter:** apagar specs.

---

## Bloco 2 — Consolidar regras e remover duplicação

### Fase 5 — `unify-lancamentos-frontend`  ·  Esforço **M–G**  ·  Risco **M**  ·  depende da Fase 4

**Requisitos**
- Receitas e despesas SHALL compartilhar camada de dados e tela, mantendo **as mesmas rotas, textos, validações e requisições HTTP**.
  - *Cenário:* o conjunto de requisições HTTP de cada tela é idêntico ao anterior (verificado pelos specs da fase 4, que não mudam).
- A regra "tipo nulo = variável" SHALL existir em um único lugar do frontend.

**Tarefas**
- [ ] 5.1 `LancamentoApi<T>` genérico (um serviço parametrizado por recurso) espelhando `criar_router_lancamentos`.
- [ ] 5.2 Componente de página e de formulário compartilhados, configurados por `LancamentoConfig` (rótulos, tipo de categoria, "fixa/variável" só em despesa).
- [ ] 5.3 `DespesasList`/`ReceitasList` viram wrappers; CSS comum extraído; `ChangeDetectionStrategy.OnPush`, `fb.nonNullable`, `inject()`, `@if/@for` nos arquivos tocados.
- [ ] 5.4 Remover código morto; medir redução de linhas (alvo informativo, não critério).

**Pronto quando:** specs da fase 4 passam **sem edição**; build de produção dentro dos budgets de `angular.json`; teste manual em 390 px e desktop.
**Risco real:** regressão visual (CSS de 595/537 linhas); mitigar com captura de tela antes/depois.
**Reverter:** `git revert` do PR; rotas e API não mudam.

### Fase 6 — `unify-clock-and-date-policy`  ·  Esforço **M**  ·  Risco **M**

**Por quê:** "hoje" é calculado em São Paulo (`dependencies.py:100`), em UTC (`services/financeiro.py:35`, e o router não passa `hoje`, `routers/financeiro.py:80`) e como meia-noite UTC (`services/importacao.py:163,195`); no front há `dataLocal`. Mesma família do bug de data do commit `bfaa6cc`.

**Requisitos**
- O backend SHALL ter um único relógio (`Relogio.hoje()` e conversão "dia civil → instante") injetado onde há "hoje".
  - *Cenário:* resumo mensal às 23h30 de São Paulo no último dia do mês usa o mês de São Paulo, igual às demais telas.
  - *Cenário:* lançamento criado pela importação e pelo formulário para a mesma data civil gravam o **mesmo instante**.
- Sem mudança de formato no JSON (datas continuam como hoje).

**Tarefas**
- [ ] 6.1 Escrever testes que fixam o comportamento atual nos casos de fronteira (mês/dia, fuso).
- [ ] 6.2 `core/relogio.py` + dependência; `DashboardService` recebe `hoje` do router.
- [ ] 6.3 Um único helper "data civil → `datetime` UTC" usado por formulário e importação.
- [ ] 6.4 ADR da política de datas (inclui o deslocamento fixo UTC-3 de `dependencies.py:90-92`).

**Pronto quando:** nenhum `datetime.now()` fora de `core/relogio.py`; teste de fronteira cobrindo 23:30 SP.
**Reverter:** PR isolado; sem migration.
**Observação:** se o teste 6.1 mostrar que o comportamento atual está **errado** para o usuário, isso é correção de comportamento e pede spec própria.

### Fase 7 — `introduce-unit-of-work`  ·  Esforço **G**  ·  Risco **A**  ·  depende da Fase 3

**Requisitos**
- Cada requisição SHALL ter **uma** fronteira de transação (sessão com `session.begin()` na dependência ou `async_sessionmaker.begin()`, conforme a documentação do SQLAlchemy); repositórios SHALL NOT chamar `commit()`.
  - *Cenário:* operação que escreve em dois repositórios e falha no segundo não deixa dados do primeiro.
  - *Cenário:* resposta 4xx de regra de negócio não persiste nada.
- Casos que hoje usam transação própria (exclusão de conta, importação "todos ou nenhum") SHALL manter o mesmo resultado observável.

**Tarefas**
- [ ] 7.1 Inventariar os 23 `commit()` (lista em `design.md`, B2) e classificar: escrita simples, multi-escrita, fora de requisição (`bootstrap.py:32`, `ia/retencao.py`).
- [ ] 7.2 Testes de atomicidade novos na lane PostgreSQL **antes** de mudar.
- [ ] 7.3 Dependência de sessão com fronteira única; migrar **um repositório por PR**, começando pelos de menor risco (`categoria`, `meta`).
- [ ] 7.4 Tarefas fora de requisição (retenção, seeds) abrem a própria transação explicitamente.
- [ ] 7.5 Remover `rollback` manuais que ficarem redundantes.

**Pronto quando:** `grep "session.commit()" app/repositories` retorna vazio; suíte SQLite + PostgreSQL verde; teste de falha a meio caminho passa.
**Risco real:** mudar o momento em que `refresh`/`id` ficam disponíveis (`repositories/financeiro.py:24-35` usa `commit` + `refresh`); erros que antes eram parciais passam a ser tudo-ou-nada. Sem a Fase 3 não fazer.
**Reverter:** por repositório migrado.

---

## Bloco 3 — Estrutura modular (Opção B), módulo a módulo

### Fase 8 — `modularize-backend-core`  ·  Esforço **M**  ·  Risco **M**

**Requisitos**
- Config, banco, segurança, erros, relógio e limitador de uso SHALL morar em `app/core/`; o limitador SHALL sair de `ia/` (hoje usado por login e exclusão de conta, `services/usuario.py:7`, `services/exclusao_conta.py:6`) e ficar atrás de uma porta (`LimitadorDeUso` como `Protocol`), mantendo a implementação em memória.
- Regra de dependência SHALL ser verificada em CI por `import-linter` (ou equivalente): `core` não importa de `modules`.

**Tarefas**
- [ ] 8.1 Criar `core/` com reexportações nos caminhos antigos (shims) para os testes continuarem passando.
- [ ] 8.2 Mover limitador e relógio; atualizar `dependencies.py`.
- [ ] 8.3 Configurar contratos do `import-linter` (**[?] ferramenta não avaliada; alternativa: regras `TID251` do ruff**).
- [ ] 8.4 Migrar imports dos testes em PR separado, depois remover os shims.

**Pronto quando:** snapshot OpenAPI idêntico; suíte verde; contrato de dependência ativo no CI.
**Risco real:** 52/62 arquivos de teste importam de `app.*`; por isso shims.
**Reverter:** `git revert` (shims mantêm compatibilidade enquanto existirem).

### Fase 9 — `modularize-backend-lancamentos-categorias`  ·  Esforço **M**  ·  Risco **M**

Primeiro módulo piloto (pequeno e bem testado).

**Requisitos**
- `app/modules/lancamentos/` e `app/modules/categorias/` SHALL conter router, service, repository, models e schemas do domínio; o resto do sistema só os usa pela interface pública do módulo (`__init__`).
- URLs e JSON SHALL permanecer idênticos (snapshot).

**Tarefas**
- [ ] 9.1 Mover `routers/financeiro.py`, `services/financeiro.py`, `repositories/financeiro.py`, `models/lancamento.py`, schemas correspondentes.
- [ ] 9.2 `ImportacaoService` (B5) passa a usar a interface do módulo em vez de montar `Receita`/`Despesa` (liga com Fase 6).
- [ ] 9.3 Dividir `dependencies.py`: `deps.py` por módulo.
- [ ] 9.4 Atualizar `CLAUDE.md` (arquitetura) **na mesma mudança**, pois o arquivo descreve as pastas.

**Pronto quando:** snapshot idêntico; `import-linter` verde; testes migrados.
**Reverter:** PR único por módulo.

### Fase 10 — `modularize-backend-remaining`  ·  Esforço **G**  ·  Risco **M**  (fatiar em sub-PRs)

- [ ] 10.1 `usuarios` (+ auth), `investimentos`, `metas`.
- [ ] 10.2 `integrations/ia/`: porta `ProvedorIA` + adaptadores + SSRF/cliente seguro/cripto; **regra de aplicação** (`persona`, `contexto`, `proposta`, `consulta`, `verificacao`, `retencao`) vai para `modules/assistente/` (resolve B3: `ia/` deixa de importar services e repositories).
- [ ] 10.3 `modules/importacao/` e `modules/assistente/`.
- [ ] 10.4 Apagar shims; `app/main.py` só monta routers dos módulos.

**Requisitos:** mesmos da Fase 9 por módulo, mais: *Cenário:* nenhum módulo de `integrations/` importa de `modules/`.
**Pronto quando:** pastas antigas (`routers/`, `services/`, `repositories/`, `ia/`) vazias e removidas; contrato de dependências ativo; snapshot idêntico.
**Ponto de parada:** o dono pode encerrar após 9 ou após metade da 10; o sistema continua coerente em qualquer ponto (por isso um módulo por PR).

---

## Bloco 4 — Convenções do frontend, operação e entrega

### Fase 11 — `align-frontend-with-angular-docs`  ·  Esforço **M**  ·  Risco **B**

**Requisitos**
- Componentes SHALL declarar `ChangeDetectionStrategy.OnPush` (prepara a v22, em que passa a ser padrão), usar `inject()` (guia de estilo oficial), `@if/@for/@switch`, `input()/output()` e **não** repetir `standalone: true`.
- Rotas SHALL ser lazy, e o guard de root SHALL usar constante/enum do papel (hoje `tipoUsuario === 1`, `app.routes.ts:26`).
- Formulários SHALL usar `fb.nonNullable` quando o valor não for nulo.
- `AuthService` SHALL usar `inject()`, não engolir erro de login (`auth.service.ts:60`) e ter o armazenamento de token isolado atrás de uma interface (a troca para cookie é decisão do dono).
  - *Cenário:* login com senha errada mostra a mesma mensagem de hoje (comportamento preservado).

**Tarefas**
- [ ] 11.1 Aplicar com `ng generate @angular/core:inject` e demais schematics de migração (**[?] conferir quais existem na v21**), um diretório por PR.
- [ ] 11.2 Rotas lazy (home, receitas, despesas, usuários, investimentos, planos, mais, conta, conectar-banco); conferir budgets do build.
- [ ] 11.3 Remover `CommonModule` e `*ngIf/*ngFor` restantes; `takeUntilDestroyed`/`toSignal`/`resource` onde simplificar `loading/error`.
- [ ] 11.4 Regra ESLint que impeça regressão (liga com 2.5).

**Pronto quando:** ESLint sem exceções novas; specs verdes sem edição de asserções; tamanho do bundle inicial não aumenta.
**Reverter:** por diretório.

### Fase 12 — `add-operability-baseline`  ·  Esforço **M**  ·  Risco **M**

**Requisitos**
- A API SHALL emitir logs estruturados com identificador de requisição e **nunca** registrar segredos, chaves de IA, texto de extrato ou senha (já há testes que cobrem vazamento: `test_ia_chave_nunca_vaza.py`, `test_ia_chave_nao_vaza_em_log_http.py`; estender).
- `GET /ready` SHALL verificar o banco; `/health` continua igual.
  - *Cenário:* banco indisponível → `/ready` 503, `/health` 200.
- Em produção a API SHALL **recusar subir** com a senha Root padrão (**mudança de comportamento: depende da decisão 8 do dono**).
- `Settings.jwt_key` SHALL ter `repr=False`.

**Tarefas**
- [ ] 12.1 Middleware/`contextvar` de request-id; formato de log; níveis por ambiente.
- [ ] 12.2 `/ready`; atualizar `render.yaml` se o dono quiser trocar o `healthCheckPath`.
- [ ] 12.3 Variável de ambiente que marca "produção" e validação no `Settings`.
- [ ] 12.4 Cabeçalhos de segurança e revisão de `allow_methods/allow_headers` no CORS (`main.py:102-103`).
- [ ] 12.5 Runbook de backup/restore do PostgreSQL (**[?] capacidades do Neon não verificadas**) e de rotação das chaves Fernet/JWT.

**Pronto quando:** testes novos de log e de `/ready`; runbook revisado.
**Reverter:** por item.

### Fase 13 — `add-handover-documentation`  ·  Esforço **M**  ·  Risco **B**  ·  (coordenar com o agente que escreve README/docs visuais)

**Requisitos**
- Um desenvolvedor novo SHALL conseguir, só pela documentação, subir banco, API e frontend, rodar todos os testes e criar uma migration, com **comandos únicos** (`make`/`just` ou scripts).
  - *Cenário:* máquina limpa, seguindo o guia, em até uma hora (medir com alguém de fora).

**Tarefas**
- [ ] 13.1 Guia de contribuição (fluxo `dev`/`main`, Conventional Commits, spec antes de comportamento, como rodar CI localmente).
- [ ] 13.2 ADRs: camadas atuais e por quê; módulos (Opção B); `IntEnum`/PascalCase legado; truncamento bcrypt; SQLite×PostgreSQL; limitador em memória; política de datas; token no `localStorage`.
- [ ] 13.3 Modelo de dados (ER gerado dos models + dicionário), glossário pt-BR↔conceito.
- [ ] 13.4 Relatório de licenças das dependências (`pip-licenses`, `license-checker` em pasta temporária) e `pip-audit`/`npm audit` (**não medidos nesta avaliação**).
- [ ] 13.5 Dependabot/Renovate e política de versões (decisão 6).
- [ ] 13.6 Revisão final da árvore de arquivos a entregar (decisão 1).

**Pronto quando:** checklist da seção 5 de `design.md` sem itens P0/P1 pendentes; leitura cruzada por alguém que não escreveu o código.
**Reverter:** documentação.

### Fase 14 (opcional, **só com decisão do dono**) — `api-v2-money-and-auth-cookie`  ·  Esforço **G**  ·  Risco **A**

- [ ] 14.1 `/api/v2` com dinheiro como string/centavos e frontend convertendo; `v1` mantido por prazo combinado.
- [ ] 14.2 Autenticação por cookie `HttpOnly` + CSRF no lugar de `localStorage`.
- [ ] 14.3 Limitador compartilhado (Redis/DB) e migrations como etapa de release, se houver mais de uma instância.

**Requisitos:** specs com cenários de compatibilidade: cliente `v1` continua funcionando; snapshot do `v1` não muda.
**Reverter:** desligar `v2`.

---

## Ordem e dependências

```mermaid
flowchart LR
  F1["1 CI + contrato + lockfile"] --> F2["2 tipos + lint + cobertura"]
  F1 --> F3["3 lane PostgreSQL"]
  F1 --> F4["4 testes das telas"]
  F4 --> F5["5 unificar lançamentos (front)"]
  F2 --> F6["6 relógio único"]
  F3 --> F7["7 Unit of Work"]
  F2 --> F8["8 core + regra de dependência"]
  F8 --> F9["9 módulo lançamentos/categorias"] --> F10["10 demais módulos + integrations/ia"]
  F5 --> F11["11 convenções Angular"]
  F3 --> F12["12 operabilidade"]
  F10 --> F13["13 documentação de entrega"]
  F12 --> F13
```

**Primeiras 3 (backend/CI):** 1 → 2 → 3, com a 4 em paralelo no frontend. Só depois de 1–4 verdes começa qualquer movimentação de código (5 em diante).

## Critérios gerais de pronto (valem para toda fase)

- [ ] Spec aprovada antes do código; CI verde; snapshot OpenAPI **inalterado** (ou alteração aprovada e versionada).
- [ ] Suítes: backend (SQLite e, a partir da fase 3, PostgreSQL) e frontend sem asserções enfraquecidas.
- [ ] `CLAUDE.md` atualizado **na mesma mudança** quando pastas, comandos ou armadilhas mudarem.
- [ ] PR pequeno, revertível sozinho, commits em inglês (Conventional Commits) na `dev`.
