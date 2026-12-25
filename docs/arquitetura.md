# Arquitetura

> Descreve o que o código faz hoje. O passo a passo dos fluxos, com a fonte de cada afirmação, está em
> [processo-do-sistema.md](processo-do-sistema.md); as rotas, em [api.md](api.md); o porquê das
> decisões, em [adr/](adr/README.md). Os desenhos são gerados por `docs/assets/generator/`.

## Visão geral

O Finance Control é um **monólito**: uma API FastAPI, um banco PostgreSQL e um frontend Angular
estático (PWA). Não há fila, worker nem microserviço. A única integração externa é o **provedor de
IA que o próprio usuário escolhe**, chamado com a chave dele.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/topologia-dark.svg">
  <img src="assets/topologia-light.svg" alt="Topologia: o navegador com o app Angular PWA baixa os arquivos de uma hospedagem estática por HTTPS e chama a API FastAPI no Render com JWT; a API usa o PostgreSQL no Neon e chama o provedor de IA escolhido pelo usuário com a chave dele." width="100%">
</picture>

| Peça | Tecnologia | Onde roda | Origem |
|---|---|---|---|
| Frontend | Angular 21 (componentes standalone, rotas com carregamento sob demanda), Vitest, service worker | Hospedagem estática (Netlify configurado; Cloudflare Pages e Vercel descritos em `DEPLOY.md`) | `frontend/finance-control/package.json`, `netlify.toml` |
| API | Python 3.12+ (imagem `python:3.13-slim`), FastAPI, SQLAlchemy 2 assíncrono, Alembic, Pydantic, bcrypt, PyJWT, `cryptography` (Fernet), `httpx`, `pypdf` | Render, plano gratuito, Docker | `backend/pyproject.toml`, `backend/Dockerfile`, `render.yaml` |
| Banco | PostgreSQL (driver `asyncpg`) | Neon em produção; contêiner `pgvector/pgvector:pg16` no `docker compose` local (a extensão `vector` é habilitada, **sem uso no código atual**) | `DEPLOY.md`, `backend/docker-compose.yml`, `backend/docker/init-pgvector.sql` |
| IA | Google, Anthropic, OpenAI ou genérico (formato OpenAI), escolhido por usuário | Serviço do provedor | `backend/app/ia/fabrica.py` |
| Testes | pytest (+ SQLite em memória para testes), Vitest | Máquina do desenvolvedor | `backend/pyproject.toml`, `CLAUDE.md` |

## Camadas do backend

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/camadas-dark.svg">
  <img src="assets/camadas-light.svg" alt="Cinco blocos em sequência: cliente HTTP, router, service, repository e model com o banco. Acima, os schemas Pydantic na borda; abaixo, dependencies.py monta cada service. Em baixo, os erros de domínio viram JSON com message e o pacote ia atende o service de IA." width="100%">
</picture>

| Camada | Pasta | Responsabilidade | Não faz |
|---|---|---|---|
| Router | `routers/` | Rotas HTTP, status, `Depends` de autenticação | Regra de negócio, SQL |
| Schema | `schemas/` | Valida a entrada e serializa a saída (camelCase, decimais como número) | Acesso a dados |
| Service | `services/` | Regras: limites, consentimento, orquestração, erros de domínio | Conhece HTTP ou SQL |
| Repository | `repositories/` | Consultas e gravações; commit da transação | Regras |
| Model | `models/` | Tabelas SQLAlchemy (`Base`, enums inteiros, tipos de data em UTC) | Lógica |
| Dependências | `dependencies.py` | Monta cada service por requisição; limitadores únicos por processo (`lru_cache`); "hoje" em São Paulo | — |
| IA | `ia/` | Contexto, verificação, pesquisa, extrato (PDF), cofre de chaves, SSRF, adaptadores | Ser chamada direto por router |

## Módulos

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/modulos-dark.svg">
  <img src="assets/modulos-light.svg" alt="Mapa de doze módulos com status: autenticação, receitas e despesas, categorias, resumo mensal, meta de aposentadoria, investimentos, provedor de IA, assistente e histórico estão na main; importar extrato em PDF está na main, sem teste real; administração Root está na main; conectar banco é apenas um preview." width="100%">
</picture>

## Comunicações entre as partes

Cada diagrama de sequência existe como SVG animado (dark e light) e como GIF. A tabela diz qual
responde a qual pergunta.

| Pergunta | Sequência | SVG | GIF |
|---|---|---|---|
| O que acontece quando o app chama a API? | Requisição autenticada | [`sequencia-requisicao`](assets/sequencia-requisicao-dark.svg) | [`requisicao-autenticada.gif`](assets/gifs/requisicao-autenticada.gif) |
| Como funcionam login, token e sessão expirada? | Autenticação | [`sequencia-autenticacao`](assets/sequencia-autenticacao-dark.svg) | [`autenticacao.gif`](assets/gifs/autenticacao.gif) |
| Como o assistente responde e confere os números? | Chat com verificação | [`sequencia-chat-verificacao`](assets/sequencia-chat-verificacao-dark.svg) | [`chat-verificacao.gif`](assets/gifs/chat-verificacao.gif) |
| Como a IA pesquisa na internet sem ver meus dados? | Chat com pesquisa | [`sequencia-chat-pesquisa`](assets/sequencia-chat-pesquisa-dark.svg) | [`chat-pesquisa.gif`](assets/gifs/chat-pesquisa.gif) |
| Como o PDF vira lançamentos? | Importação | [`sequencia-importacao`](assets/sequencia-importacao-dark.svg) | [`importacao-pdf.gif`](assets/gifs/importacao-pdf.gif) |

### Regras de comunicação (confirmadas no código)

1. O navegador **só fala com a hospedagem estática e com a API**. Nunca com o banco nem com o provedor de IA.
2. A API é a **única** a chamar o provedor de IA, sempre com a chave **do usuário dono da requisição**, decifrada no momento da chamada.
3. Toda chamada a provedor passa por `ClienteSeguro` (HTTPS, IP público validado a cada chamada, sem redirecionamento, sem proxy, resposta ≤ 2 MiB).
4. A pesquisa na internet é uma **segunda chamada** ao provedor com **só a consulta**; os dados do usuário não vão nela.
5. Nada que a IA devolva altera dados: a proposta de plano é só um objeto na resposta; salvar é uma chamada do usuário a `POST /planos-investimento`.
6. A importação **não grava** até a confirmação, que revalida tudo.

## Modelo de dados

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/modelo-de-dados-dark.svg">
  <img src="assets/modelo-de-dados-light.svg" alt="Tabelas do PostgreSQL: Usuarios no centro; Despesas, Receitas, Categorias, ConfiguracoesIA, MensagensChat e MetasAposentadoria apontam para o usuário com cascata; PlanosInvestimento guarda o UsuarioId sem chave estrangeira; CarteirasModelo e suas classes formam um catálogo sem dono." width="100%">
</picture>

Pontos que importam ao operar:

- `PlanosInvestimento.UsuarioId` **não é chave estrangeira**: a exclusão de conta (`ContaRepository.apagar_tudo`) apaga os planos explicitamente, numa transação com as demais tabelas.
- Os testes usam SQLite sem `PRAGMA foreign_keys`: a cascata de FK **não é exercitada** nos testes; valide no PostgreSQL (`CLAUDE.md`).
- Receitas e despesas são tabelas separadas com colunas idênticas (`models/lancamento.py`).
- Enums são gravados como inteiros e fazem parte do contrato da API.

## Segurança

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/seguranca-dark.svg">
  <img src="assets/seguranca-light.svg" alt="Doze barreiras de segurança, da mais externa à mais interna: CORS e HTTPS, limite de login, JWT com consulta ao banco, isolamento por dono, chave de IA cifrada, guarda de SSRF, consentimento, minimização, valores em reais conferidos, pesquisa sem dados do usuário, entrada não confiável e gravação atômica." width="100%">
</picture>

| # | Barreira | Onde está no código |
|:-:|---|---|
| 1 | CORS por lista de origens | `main.py` (`CORSMiddleware`), `config.cors_origins` |
| 2 | Limite de login por e-mail (10/min) | `services/usuario.autenticar`, `ia/limite.py` |
| 3 | JWT validado e usuário consultado no banco | `security.decodificar_token`, `dependencies.get_usuario_atual` |
| 4 | Isolamento por dono | Todos os routers usam `usuario.id` do token |
| 5 | Chave de IA cifrada, nunca devolvida | `ia/criptografia.py`, `schemas/ia.py` |
| 6 | Guarda de SSRF | `ia/ssrf.py`, `ia/cliente_seguro.py` |
| 7 | Consentimento | `services/ia.py`, `routers/importacao.py` |
| 8 | Minimização de dados | `ia/contexto.py`, `ia/extrato_minimizacao.py` |
| 9 | Valores em R$ verificados (falha fechada) | `ia/verificacao.py` |
| 10 | Pesquisa sem dados do usuário | `ia/consulta.py` |
| 11 | Entrada não confiável (PDF, texto de lançamento, internet) | `ia/extrato_pdf.py`, `ia/contexto.neutralizar`, `ia/pesquisa.py` |
| 12 | Gravação atômica | `repositories/importacao.py`, `repositories/conta.py` |

Limites conhecidos (também em [processo-do-sistema.md](processo-do-sistema.md#pendências-e-decisões-em-aberto)):
limitadores em memória por processo; `Settings.jwt_key` aparece no `repr`; defina `JWT_KEY` e
`ROOT_INITIAL_PASSWORD` em produção; token no `localStorage` (exposto a XSS, sem refresh token).

## Frontend

`frontend/finance-control/src/app/`:

| Pasta | Conteúdo |
|---|---|
| `core/` | `AuthService` (token e usuário em signals + `localStorage`), `authInterceptor`, `api.config.ts`, serviços de dashboard, conta e tema |
| `features/` | Uma pasta por tela: login, registro, esqueci-senha, home, receitas, despesas, investimentos, planos, meta, chat, ia (provedor), importar-extrato, conta, usuários (Root), conectar-banco (preview), mais |
| `layout/` | Layout principal: barra de abas no celular, barra lateral no desktop |
| `shared/` | Ícones, máscara de valor, diálogos, renderização de markdown, `dataLocal()` |

Rotas protegidas por `authGuard` (token presente); `conectar-banco` exige `rootGuard`. O controle de
acesso de verdade é o do backend (por exemplo, `GET /usuarios` é `exigir_root`). O tema claro/escuro
usa as variáveis `--fc-*` de `src/styles.css`. O service worker (`ngsw-config.json`) faz cache só de
arquivos estáticos e é registrado fora do modo de desenvolvimento.

## Ambientes e deploy

| Ambiente | Banco | API | Frontend |
|---|---|---|---|
| Local | `docker compose up -d` em `backend/` (Postgres em `127.0.0.1:5434`) | `uvicorn app.main:app --reload --port 5188` | `ng serve` (`http://localhost:4200`, aponta para a API na porta 5188 do mesmo host) |
| Produção | Neon | Render (Blueprint `render.yaml`, `/health`) | Hospedagem estática com `API_URL` no build |

Branch de produção: `main`; dia a dia: `dev` (`CLAUDE.md`). **Gatilho do deploy da API e da
hospedagem (automático ou manual, e de qual branch): a definir**; não está no repositório. O CI roda no
GitHub Actions (`.github/workflows/ci.yml`): lint e testes do backend, conferência do `requirements.lock`, build da imagem, testes e build do frontend,
em pull requests e em pushes na `dev` e na `main`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/desenvolvimento-dark.svg">
  <img src="assets/desenvolvimento-light.svg" alt="Fluxo de desenvolvimento em seis passos: spec aprovada, testes, código, commit na dev, pull request da dev para a main e deploy. Abaixo, as branches main e dev." width="100%">
</picture>
