# Processo do sistema

> **Fonte:** o código em `backend/app/**` e `frontend/finance-control/src/app/**`, os testes em
> `backend/tests/**`, as mudanças em `openspec/changes/**`, `CLAUDE.md`, `DEPLOY.md`, `render.yaml`
> e `netlify.toml`. Quando o código e uma spec divergem, **o código manda**. O que o repositório
> não confirma aparece como **"a definir"**. Os diagramas e GIFs de `docs/assets/` são
> desenhados a partir deste documento.

Legenda de origem de cada afirmação: **[código]** confirmado no código · **[spec]** descrito em
`openspec/` · **[doc]** descrito em `CLAUDE.md`/`DEPLOY.md` · **[conceito]** ilustração.

## Atores

| Ator | Papel | Vê / faz | Origem |
|---|---|---|---|
| Usuário Normal | Cliente do sistema | Lança receitas e despesas, vê o resumo mensal, define meta e planos, conversa com o assistente, importa extrato. **Só enxerga os próprios dados.** | `models/enums.py` (`TipoUsuario.Normal`), todas as rotas filtram por `usuario.id` do token |
| Usuário Root | Administrador do sistema | Lista usuários (`GET /usuarios`), lê/renomeia qualquer usuário, altera categorias do sistema. **Não acessa dados financeiros de clientes** (as rotas financeiras usam sempre o id do próprio token). Não pode ser excluído. | `routers/usuarios.py` (`exigir_root`), `services/categoria.py`, `services/exclusao_conta.py` |
| Navegador / PWA | Frontend Angular 21 instalável | Guarda o token, anexa `Authorization: Bearer`, desloga em 401. | `frontend/.../core/interceptors/auth.interceptor.ts`, `app.config.ts` |
| API FastAPI | Backend | Autentica, aplica regras, fala com o banco e com o provedor de IA do usuário. | `backend/app/main.py` |
| PostgreSQL | Banco | Guarda tudo, inclusive a chave de IA **cifrada**. | `database.py`, `models/**` |
| Provedor de IA do usuário | Serviço externo (Google, Anthropic, OpenAI ou genérico no formato OpenAI) | Recebe contexto + pergunta com a **chave do próprio usuário**. | `ia/fabrica.py`, `ia/adaptadores/*` |

## Topologia

| Peça | Onde roda | Como se comunica | Origem |
|---|---|---|---|
| Frontend estático (Angular, PWA com service worker) | Netlify está configurado (`netlify.toml`); `DEPLOY.md` também aceita Cloudflare Pages e Vercel (`vercel.json`, `_redirects`) | O navegador baixa HTML/JS/CSS; o service worker faz cache **só de arquivos estáticos** (`ngsw-config.json` não tem `dataGroups`, então respostas da API não são cacheadas) | `netlify.toml`, `DEPLOY.md`, `ngsw-config.json` |
| API | Render, plano gratuito, Docker (`render.yaml`: `healthCheckPath: /health`) | HTTPS, JSON em camelCase, prefixo `/api`; `GET /health` fora do prefixo | `render.yaml`, `backend/Dockerfile`, `main.py` |
| Banco | Neon (PostgreSQL) em produção; Postgres + pgvector no `docker compose` local | A API converte `postgresql://…?sslmode=require` para o driver assíncrono sozinha | `config.normalizar_url_banco`, `DEPLOY.md`, `backend/docker-compose.yml` |
| CORS | Lista de origens permitidas | `CORS_ORIGINS` (JSON); padrão `["http://localhost:4200"]`; métodos e cabeçalhos liberados para essas origens | `config.py`, `main.py` |
| Endereço da API no frontend | Definido no build | `API_URL` no build de produção; em desenvolvimento, `http://<host da página>:5188/api` | `core/config/api.config.ts`, `scripts/build-prod.mjs` |
| Plano gratuito do Render | A API dorme após ~15 min sem uso; o primeiro acesso leva ~30 s | — | `DEPLOY.md` |

Deploy: o repositório descreve a API por Blueprint (`render.yaml`). **Qual branch o Render publica
e se o deploy é automático ou manual: a definir** (não está no repositório; o `CLAUDE.md` diz
apenas que `main` é produção e `dev` é o dia a dia).

## Autenticação e sessão

1. **Registro** (`POST /api/auth/registro`): o e-mail é normalizado (minúsculas, sem espaços) e validado; a senha precisa de 8+ caracteres, no máximo 72 bytes, ao menos uma letra e um número. O usuário nasce sempre **Normal**. A resposta já traz o token. (`schemas/usuario.py`, `services/usuario.py::criar`)
2. **Login** (`POST /api/auth/login`): **toda tentativa conta** no limite de **10 por minuto por e-mail**, existindo conta ou não; passado o limite, responde 429 com `Retry-After` **sem conferir a senha**. Senha ou e-mail errados dão a mesma mensagem (`Email ou senha inválidos.`). (`services/usuario.py::autenticar`, `dependencies.get_limitador_login`)
3. **Token:** JWT HS256 com `sub`, `email`, `tipo_usuario`, `iss`, `aud`, `exp` (60 min por padrão, `jwt_expiration_minutes`). Não há refresh token. (`security.py`)
4. **Cada requisição protegida:** valida assinatura, emissor, audiência e validade **e consulta o banco** para ver se o usuário ainda existe (token de conta apagada dá 401). O tipo (Normal/Root) vem do token. (`dependencies.get_usuario_atual`)
5. **Frontend:** guarda token e usuário no `localStorage`; o interceptor anexa o `Bearer`; um **401 numa requisição que levava token** desloga e manda para `/login?motivo=expirada`. Um 401 do próprio login (sem token) não desloga. (`auth.service.ts`, `auth.interceptor.ts`)
6. **Senha inicial do Root:** vale só na primeira subida com banco vazio, vem de `ROOT_INITIAL_PASSWORD`; a API avisa no log se continua no valor padrão. (`bootstrap.py`, `main.avisar_se_root_padrao`)
7. **Esqueci a senha** (`POST /api/auth/esqueci-senha`): resposta sempre igual, exista a conta ou não. **O envio de e-mail não está implementado.** (`routers/auth.py`)
8. **Excluir a própria conta** (`DELETE /api/usuarios/{id}`): pede a senha, limite de 5 tentativas/min, nem o Root exclui conta alheia e a conta Root não se exclui. Apaga mensagens, meta, configuração de IA, planos, despesas, receitas, categorias e o usuário **numa transação**. (`services/exclusao_conta.py`, `repositories/conta.py`)

## Camadas do backend

`routers/` → `services/` → `repositories/` → `models/`; `schemas/` (Pydantic, JSON camelCase) na
borda; `dependencies.py` monta os services de cada requisição (sessão, usuário, limitadores, `hoje`).
Erros de domínio herdam de `ErroDominio` e viram `{"message": ...}` com o status da classe:
400 `ErroNegocio`, 401 `NaoAutenticado`, 403 `Proibido`, 404 `NaoEncontrado`, 422 `ErroValidacao`,
429 `LimiteExcedido` (com `Retry-After`), 502 `LimiteDoProvedor`/`ProvedorIndisponivel`, 503
`IAIndisponivel`. Erro de validação do Pydantic vira 422 com `message` e `errors[]`.
(`exceptions.py`, `main.py`, `CLAUDE.md`)

Na subida, o `lifespan` aplica as migrations (`alembic upgrade head`), semeia categorias, carteiras
modelo e o Root, avisa se a IA está desligada e liga a limpeza do histórico do chat
(`bootstrap.py`, `main._ciclo_de_vida`). Sem `IA_CHAVES_CRIPTOGRAFIA` válida **só a IA** fica
desligada (rotas de IA respondem 503); o resto funciona.

## Lançamentos, categorias, dashboard, meta e planos

| Área | Regra confirmada | Origem |
|---|---|---|
| Receitas e despesas | Tabelas separadas com colunas idênticas; um único CRUD genérico (`criar_router_lancamentos`). Lançamento de outro usuário é tratado como inexistente (404). Tipo Fixo ou Variável (nulo = antigo, tratado como Variável). | `routers/financeiro.py`, `services/financeiro.py`, `models/lancamento.py` |
| Categorias | Do sistema (sem dono; só o Root altera, ninguém exclui) ou do usuário. Lançamento só aceita categoria do sistema ou própria. | `services/categoria.py` |
| Resumo mensal | `GET /dashboard/resumo-mensal?ultimosMeses=` (1–120, padrão 12): receitas, despesas, fixas, variáveis e economizado por mês; meses sem lançamento são omitidos. | `routers/financeiro.py`, `DashboardService` |
| Meta de aposentadoria | Uma por usuário; idade atual calculada (18–80), idade desejada > atual e ≤ 100, renda > 0; erros 422. | `services/meta.py` |
| Carteira recomendada | Carteira modelo por perfil de risco, objetivo e prazo; catálogo semeado no banco. | `services/investimento.py`, `seeds.py` |
| Planos de investimento | Salvos pelo usuário. `PlanoInvestimento.usuario_id` **não tem FK**: por isso a exclusão da conta apaga os planos explicitamente. | `models/investimento.py`, `repositories/conta.py` |
| Datas | "Hoje" é o dia do calendário em São Paulo (UTC−3 fixo). O frontend usa `dataLocal()` para não virar "amanhã" depois das 21h. Lançamentos são gravados à meia-noite UTC. | `dependencies.data_local`, `shared/data-local/data-local.ts` |
| Conectar banco (Open Finance) | **Não implementado**: tela de preview com botões "Em breve", só acessível ao Root. | `features/conectar-banco`, `app.routes.ts` |

## Assistente de IA (chat)

### Configuração e consentimento
- Cada usuário cadastra **um** provedor (Google, Anthropic, OpenAI ou genérico = formato OpenAI em endereço próprio), o modelo e **a própria chave**. O custo da IA é de quem usa. (`routers/ia.py`, `services/ia.py`)
- **Consentimento obrigatório** no cadastro/substituição (`consentimento: true`, registrado em `consentimento_em`). Apagar a configuração apaga a chave cifrada e **revoga o consentimento**. (`services/ia.py`, `schemas/ia.py`)
- A chave é **cifrada em repouso** (Fernet/`MultiFernet`; a primeira chave cifra, todas decifram, o que permite rotação). A API só devolve os 4 últimos caracteres. Erros de validação não ecoam o corpo (`hide_input_in_errors`). (`ia/criptografia.py`, `models/configuracao_ia.py`)
- Endereço do provedor genérico: HTTPS obrigatório e **só IP público** (guarda de SSRF), checado no cadastro **e a cada chamada**; a conexão vai direto ao IP validado, sem redirecionamento e sem proxy; resposta limitada a 2 MiB. (`ia/ssrf.py`, `ia/cliente_seguro.py`)
- Teste de chave: `POST /ia/provedor/teste`, até 10 s, 5 por minuto. (`services/ia.py::TesteChaveService`)

### Uma pergunta (`POST /api/ia/chat`) — `AssistenteService.perguntar`
1. Carrega a configuração; sem ela → 400 pedindo para cadastrar o provedor.
2. Decifra a chave e monta o adaptador (`FabricaDeProvedor`).
3. Limite de **10 perguntas por minuto** por usuário (429 sem chamar o provedor).
4. Detecta se a pergunta cita um mês (`ia/periodo.py`).
5. **Monta o contexto no servidor** (`ContextoService`): resumo mensal dos últimos 12 meses, até **500 lançamentos** do período (mês citado ou últimos 3 meses), planos e meta. **Nome, e-mail e id do usuário não entram.** Textos digitados pelo usuário são neutralizados (`{ } < >`) para não forjar marcadores. (`ia/contexto.py`, `services/contexto_assistente.py`)
6. Anexa as **últimas 10 mensagens** do histórico (alternadas usuário/assistente).
7. Chama o provedor com prazo de 60 s. Qualquer falha inesperada vira `ProvedorIndisponivel` **descartando a causa** (ela poderia conter a chave).
8. Se a resposta foi cortada por limite de tokens (`TextoCortado`), tira blocos incompletos e acrescenta o aviso para o usuário pedir "continue".
9. **Caminho A — resposta sobre os dados:**
   - extrai a proposta de plano (`<plano>{json}</plano>`), se houver, validando campos e limites (prazo 1–60 anos, taxa ≤ 30, valores ≤ 10¹²); proposta inválida é descartada com aviso;
   - **verifica os valores** (`verificar_valores`): `{{chave}}` é trocado pelo valor que o **servidor** calculou; chave inexistente bloqueia; **todo valor em R$ solto** precisa ser igual a um valor calculado pelo servidor ou citado na própria pergunta, senão a resposta é **bloqueada**; marcação malformada também bloqueia (**falha fechada**); valores dentro de `<simulacao>` não são verificados e saem rotulados como hipotéticos; **percentuais soltos não bloqueiam**;
   - se bloqueada, o usuário **nunca vê o texto do modelo**: vê `mensagem_de_divergencia` com os valores certos calculados pelo sistema; a proposta de plano também é descartada;
   - acrescenta "Período considerado: …".
10. **Caminho B — pesquisa na internet** (decidida pela IA): se o modelo responde só `<pesquisar>consulta</pesquisar>` **e o provedor é o Google** (único adaptador com `pesquisar`, que usa `google_search` do Gemini), o servidor:
    - valida o formato (5–200 caracteres, uma linha, sem `< > { } [ ] %` nem `R$`);
    - **recusa a consulta se repetir palavra** que o usuário digitou (descrições, nomes) **ou número** dos dados enviados (`consulta_e_segura`; anos 1900–2100 e números de até 2 dígitos passam);
    - confere o limite de **20 pesquisas por dia**;
    - faz uma segunda chamada **só com a consulta** (sem dados e sem histórico), com outra persona que não tem acesso aos dados do usuário;
    - remove links escritos pelo modelo e acrescenta rodapé com **data** e **fontes** devolvidas pelo provedor; a resposta leva `pesquisaNaInternet: true`. **A verificação de valores não se aplica** (os números vêm da internet; o rodapé avisa).
    - Com provedor sem busca, a marcação `<pesquisar>` é só removida do texto.
11. Grava o par pergunta/resposta **exibida** (nunca a saída crua do modelo). Sem resposta exibível, nada é gravado.

Outros pontos: o assistente **não altera dados**; salvar a proposta de plano é uma ação do usuário
no frontend (`POST /api/planos-investimento`). Só trata de finanças pessoais e não indica ativo ou
produto específico nem promete rentabilidade (`ia/persona.py`).

### Histórico
`GET /ia/chat/historico` (padrão 200, máximo 500) e `DELETE` funcionam mesmo com a IA desligada.
Um job no `lifespan` apaga mensagens com **mais de 12 meses**, na subida e a cada 24 h
(`ia/retencao.py`).

## Importação de extrato ou fatura em PDF

Dois passos, **sem estado no servidor**; o PDF **não é guardado** (`services/importacao.py`).

**Passo 1 — `POST /api/importacao/extrato?origem=conta|cartao&consentimento=true`**
O **PDF é o corpo cru da requisição** (`Content-Type: application/pdf`), não multipart (`routers/importacao.py`, `design.md` D7).

| # | Etapa | Detalhe | Origem |
|:-:|---|---|---|
| 1 | Consentimento | Sem `consentimento=true` → 400. A cada importação, de novo. | `ImportacaoService.prever` |
| 2 | Provedor | Sem configuração de IA → 400. | idem |
| 3 | Limite diário | **10 leituras por usuário por dia.** Só depois disso o corpo é lido (a leitura é passada como função). | idem, `dependencies.get_limitador_importacao` |
| 4 | Leitura do corpo | Em blocos; para ao passar de **5 MB**. | `routers/importacao._ler_corpo` |
| 5 | Validação do PDF (em thread, fora do event loop) | assinatura `%PDF-`; senha de abertura vazia aceita, senha real recusada; até **20 páginas**; até **120.000 caracteres**; precisa ter texto (PDF escaneado é recusado). Tudo em memória. | `ia/extrato_pdf.py` |
| 6 | Remoção de identificação | CPF, CNPJ, agência, conta, cartão, e-mail e nome do titular viram `[removido]`. **É redução por padrões, não anonimização**: descrições de compra e nomes de terceiros (ex.: Pix) continuam. | `ia/extrato_minimizacao.py` |
| 7 | IA organiza | Instrução própria (o texto do PDF é dado, nunca instrução), com as categorias do usuário e as do sistema; saída em lista JSON compacta; até 16.384 tokens e **120 s**. | `ia/extrato_ia.py`, `services/importacao.py` |
| 8 | Resposta cortada | `TextoCortado` → erro pedindo período menor (ou cadastro manual da fatura). **Lista parcial nunca é mostrada.** | `ImportacaoService.prever` |
| 9 | Leitura fail-closed | Qualquer linha fora do formato invalida a resposta inteira (`RespostaInvalida` → "a IA não conseguiu organizar"). | `extrato_ia.interpretar` |
| 10 | **Conferência contra o PDF** | Um item só entra se o **valor aparece no texto do PDF**; os demais são descartados. Data, descrição e sinal ainda dependem da revisão. | `extrato_ia.interpretar`, `design.md` D4 |
| 11 | Marcações | `possivelRepetido` (mesma natureza + data + valor já lançados, por **contagem**: dois cafés iguais não se anulam); selos `estorno`, `pagamento_fatura`, `transferencia`. Itens com selo ou repetidos vêm **desmarcados**. | `ImportacaoService._montar` |
| 12 | Prévia | Devolve até **300 itens**; **nada foi gravado**. | `schemas/importacao.py` |

**Passo 2 — `POST /api/importacao/confirmar`:** recebe os itens revisados, **revalida** as
categorias (do sistema ou do usuário e do tipo certo) e grava receitas e despesas **numa única
transação: todos ou nenhum** (`ImportacaoRepository.inserir_todos`). O frontend mostra as etapas
escolher → lendo → revisar → pronto (`importar-extrato.component.ts`).

**Status:** na `main` (`c4a5ea2`, PR 13); em produção depende do deploy da API no Render.
**Ainda não foi testada com o Gemini real nem com PDF de banco real**: a tarefa 10 de
`openspec/changes/import-bank-statement-pdf/tasks.md` segue em aberto.

## Limites e prazos

Todos os limitadores são **em memória, por processo** (`ia/limite.py`): com mais de um processo
o limite efetivo é maior; reiniciar a API zera a contagem. Chamadas recusadas não consomem cota.

| Escopo | Limite | Origem |
|---|---|---|
| Login | 10/min por e-mail (conta ou não) | `dependencies.py` |
| Pergunta ao assistente | 10/min por usuário | idem |
| Pesquisa na internet | 20/dia por usuário | idem |
| Teste de chave de IA | 5/min por usuário (prazo 10 s) | idem, `services/ia.py` |
| Leitura de extrato | 10/dia por usuário | idem |
| Confirmação de senha para excluir conta | 5/min por usuário | idem |
| Token JWT | 60 min, sem refresh | `config.py` |
| PDF | 5 MB · 20 páginas · 120.000 caracteres · prévia de até 300 itens | `ia/extrato_pdf.py`, `schemas/importacao.py` |
| Prazos de IA | chat 60 s · pesquisa 60 s · importação 120 s | `services/assistente.py`, `services/importacao.py` |
| Tokens de saída | 4.096 (chat e pesquisa) · 16.384 (importação) | `ia/adaptadores/*` |
| Contexto do chat | resumo de 12 meses · até 500 lançamentos · 10 mensagens de histórico | `ia/contexto.py`, `services/assistente.py` |
| Retenção do histórico | 12 meses, limpeza a cada 24 h | `ia/retencao.py` |

## Barreiras de segurança (da mais externa à mais interna)

1. **CORS** com lista de origens (`CORS_ORIGINS`) e HTTPS nos provedores de hospedagem.
2. **Limite de tentativas de login** por e-mail, antes de conferir a senha.
3. **JWT** validado (assinatura, emissor, audiência, validade) **mais consulta ao banco** a cada requisição.
4. **Isolamento por dono:** todo acesso a dado financeiro filtra pelo id do token; Root não lê dados de clientes.
5. **Chave de IA cifrada** (Fernet), nunca devolvida, nunca em log ou em mensagem de erro (testes `test_ia_chave_nunca_vaza`, `test_ia_chave_em_repouso`).
6. **Guarda de SSRF** a cada chamada ao provedor, sem redirecionamento nem proxy, resposta ≤ 2 MiB.
7. **Consentimento** explícito antes de qualquer dado ir ao provedor (cadastro da IA; a cada importação).
8. **Minimização:** contexto do chat sem nome/e-mail/id; extrato sem CPF/CNPJ/conta/cartão/e-mail/nome.
9. **Verificação de valores em R$** (falha fechada) nas respostas sobre os dados do usuário.
10. **Pesquisa sem dados do usuário:** consulta validada e recusada se repetir dado privado.
11. **Entrada não confiável:** PDF validado e lido em memória; texto de PDF, de lançamentos e da internet tratado como dado, nunca como instrução.
12. **Gravação atômica** na importação e na exclusão de conta.

## Desenvolvimento

- Branches `main` (produção) e `dev` (dia a dia); nunca commitar na `main`. Commits em inglês, Conventional Commits. (`CLAUDE.md`)
- Mudança de comportamento começa por spec aprovada em `openspec/changes/`. (`CLAUDE.md`)
- Testes: `cd backend; .\.venv\Scripts\python.exe -m pytest`; o `CLAUDE.md` registra **904 passando em 2026-12-15** (número não reexecutado nesta documentação). Pastas `tests/unit`, `integration`, `e2e`, com provedor de IA falso. Frontend: Vitest (`npm test`).
- Migrations: Alembic, aplicadas na subida; `--autogenerate` erra em `IntEnumColumn`, revisar o arquivo. (`CLAUDE.md`)
- **CI:** GitHub Actions (`.github/workflows/ci.yml`): lint e testes do backend, conferência do `requirements.lock`, build da imagem, testes e build do frontend.

## Pendências e decisões em aberto

| Decisão / fato | O que falta |
|---|---|
| Deploy da API (branch e automático × manual) | Não está no repositório; confirmar no painel do Render. |
| Importação de PDF na produção | Está na `main`; falta o deploy da API. |
| Importação com Gemini e PDF reais | Tarefa 10 do OpenSpec aberta; nunca exercitada com banco real. |
| Pesquisa na internet com outros provedores | Só o adaptador do Google implementa; Anthropic/OpenAI/genérico não pesquisam. |
| Recuperação de senha | Sem envio de e-mail. |
| Open Finance (Conectar banco) | Preview; depende de participação no ecossistema do Banco Central. |
| Limitadores em memória | Com mais de um processo/instância o limite não é global; a definir se vira Redis ou tabela. |
| `Settings.jwt_key` no `repr` e `ROOT_INITIAL_PASSWORD` com padrão conhecido | Definir os dois em produção (`CLAUDE.md`). |
| Cascata de FK não exercitada nos testes SQLite | Validar no PostgreSQL (`CLAUDE.md`). |
| Proteção de branch | Exigir o CI na `main` e na `dev` (configuração no GitHub). |
| Specs consolidadas | `openspec/specs/` está vazio; duas mudanças ainda trazem "rascunho para aprovação" no título (`auto-web-research`, `improve-assistant-research`), embora o código delas esteja na `main`. |
