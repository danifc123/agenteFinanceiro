<div align="center">

<img src="docs/assets/gifs/hero.gif" alt="Animação conceitual do Finance Control em quatro passos: lançar receitas e despesas; importar o PDF do extrato ou da fatura e revisar antes de gravar; perguntar ao assistente que usa a chave de IA do próprio usuário; e o servidor conferir cada valor em reais da resposta." width="560">

<br>

![Status](https://img.shields.io/badge/status-em%20evolu%C3%A7%C3%A3o-FFC857?style=for-the-badge&labelColor=0B1020)
![Importação](https://img.shields.io/badge/importa%C3%A7%C3%A3o%20PDF-s%C3%B3%20na%20dev-FF8076?style=for-the-badge&labelColor=0B1020)
![IA](https://img.shields.io/badge/IA-traga%20a%20sua%20chave-A79EFF?style=for-the-badge&labelColor=0B1020)

![Angular](https://img.shields.io/badge/Angular-21%20PWA-0B1020?logo=angular&logoColor=DD0031)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-0B1020?logo=fastapi&logoColor=36D6A4)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-0B1020?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Render-0B1020?logo=docker&logoColor=2496ED)
![pt-BR](https://img.shields.io/badge/idioma-pt--BR-0B1020)

**[O que é](#o-que-e)** · **[Como funciona](#como-funciona)** · **[Arquitetura](#arquitetura)** · **[Assistente de IA](#assistente)** · **[Importação de PDF](#importacao)** · **[Segurança](#seguranca)** · **[Status](#status)** · **[Instalação](#instalacao)** · **[Desenvolvimento](#desenvolvimento)** · **[Documentação](#documentacao)**

</div>

> **Honestidade de status.**
> - A **produção (`main`)** tem lançamentos, categorias, resumo mensal, meta de aposentadoria, planos de investimento, provedor de IA próprio e o assistente de chat com verificação de valores e pesquisa na internet.
> - A **importação de extrato e fatura em PDF** está na `main` (a API precisa ser publicada no Render para o recurso funcionar em produção) e **ainda não foi testada com o Gemini real nem com um PDF de banco real**.
> - **"Conectar banco" (Open Finance) não existe**: é só uma tela de preview com botões "Em breve". **Recuperar senha não envia e-mail** (não implementado).
> - Os diagramas e as animações são **ilustrações conceituais** geradas do código, não capturas de tela. A API é privada: não há instância pública para testar.

## Sumário

1. [O que é](#o-que-e)
2. [Como funciona](#como-funciona)
3. [Arquitetura](#arquitetura)
4. [Assistente de IA](#assistente)
5. [Importação de extrato em PDF](#importacao)
6. [Segurança e privacidade](#seguranca)
7. [Status por funcionalidade](#status)
8. [Instalação e comandos](#instalacao)
9. [Fluxo de desenvolvimento](#desenvolvimento)
10. [Documentação e pendências](#documentacao)

---

<a id="o-que-e"></a>

## O que é

**Finance Control** é um controle de **receitas e despesas** com resumo mensal, meta de aposentadoria,
planos de investimento e um **assistente de IA** que conversa sobre as finanças do próprio usuário. É um
app instalável (PWA), pensado para uso diário no celular.

| | Princípio | Na prática |
|---|---|---|
| 🔑 | **A IA é de quem usa** | Cada usuário cadastra o próprio provedor (Google, Anthropic, OpenAI ou genérico) com a **própria chave**, guardada **cifrada**. O operador não paga nenhuma chamada. |
| ✅ | **Número de IA não passa sem conferência** | Todo valor em R$ da resposta precisa ter sido calculado pelo servidor. Se algo não confere, o usuário **não vê o texto do modelo**, só os valores certos. |
| 🙋 | **O usuário decide** | A IA ensina e propõe; **nunca altera dados**. Um plano proposto só existe se o usuário salvar; a importação só grava depois da revisão. |
| 🔒 | **Dado financeiro é do dono** | Toda consulta filtra pelo id do token; até o administrador (Root) não lê lançamentos de clientes. |

<a id="como-funciona"></a>

## Como funciona

O app Angular vem de uma hospedagem estática e conversa **só com a API**. A API valida o token a cada
pedido, aplica as regras e fala com o PostgreSQL e, quando o usuário pergunta algo ao assistente, com o
provedor de IA dele.

<div align="center">
<img src="docs/assets/gifs/requisicao-autenticada.gif" alt="Animação de uma requisição autenticada em oito passos: o navegador abre o app na hospedagem estática, que devolve HTML, JS e CSS; o interceptor anexa o token; o navegador faz GET /api/despesas; a API valida o JWT, confere no PostgreSQL que o usuário existe e busca só as despesas dele; devolve 200 com JSON." width="460">
<br><sub>Uma requisição autenticada, de ponta a ponta. Ilustração conceitual gerada do código.</sub>
</div>

| # | Passo | Quem | Onde está no código |
|:-:|---|---|---|
| 1 | O navegador baixa o app (HTML, JS, CSS; o service worker guarda só arquivos estáticos) | Navegador ↔ hospedagem | `ngsw-config.json`, `netlify.toml` |
| 2 | O interceptor acrescenta `Authorization: Bearer <token>` | Frontend | `core/interceptors/auth.interceptor.ts` |
| 3 | A API valida o CORS e o JWT (assinatura, emissor, audiência, prazo) | API | `main.py`, `security.py` |
| 4 | Confere no banco que o usuário ainda existe | API ↔ PostgreSQL | `dependencies.get_usuario_atual` |
| 5 | Router → service → repository: só linhas do id do token | API | `routers/`, `services/`, `repositories/` |
| 6 | Responde JSON em camelCase; em erro, `{ "message": … }` | API | `schemas/base.py`, `exceptions.py` |

<details>
<summary><b>🔍 Ver o diagrama completo (SVG animado) · login, token e sessão expirada</b></summary>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/sequencia-requisicao-dark.svg">
  <img src="docs/assets/sequencia-requisicao-light.svg" alt="Sequência de oito passos entre hospedagem, navegador, API e PostgreSQL para uma requisição autenticada." width="100%">
</picture>

<div align="center">
<img src="docs/assets/gifs/autenticacao.gif" alt="Animação do login em nove passos: o navegador envia e-mail e senha; a API conta a tentativa (10 por minuto por e-mail), busca o usuário e confere a senha com bcrypt; devolve um JWT de 60 minutos que o navegador guarda; depois, com o token vencido, a API responde 401 e o interceptor desloga e abre o login." width="460">
</div>

| Regra | Valor | Origem |
|---|---|---|
| Tentativas de login | 10 por minuto **por e-mail**, existindo ou não; 429 com `Retry-After` | `services/usuario.autenticar` |
| Senha nova | 8+ caracteres, até 72 bytes, letra e número | `schemas/usuario.py` |
| Token | JWT HS256, 60 min, sem refresh; guardado no `localStorage` | `security.py`, `auth.service.ts` |
| 401 com token | O interceptor desloga e abre `/login?motivo=expirada` | `auth.interceptor.ts` |

</details>

<a id="arquitetura"></a>

## Arquitetura

Um **monólito**: uma API FastAPI, um PostgreSQL e um frontend estático. Sem fila nem worker. A única
integração externa é o provedor de IA escolhido pelo usuário.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/topologia-dark.svg">
  <img src="docs/assets/topologia-light.svg" alt="Topologia: o navegador com o app Angular PWA baixa os arquivos de uma hospedagem estática e chama a API FastAPI no Render por HTTPS com Bearer; a API usa o PostgreSQL no Neon por SQL com TLS e chama o provedor de IA escolhido pelo usuário com a chave dele." width="100%">
</picture>

### Camadas do backend

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/camadas-dark.svg">
  <img src="docs/assets/camadas-light.svg" alt="Cliente HTTP, router, service, repository e model com o banco, com schemas Pydantic na borda, dependencies.py montando cada service, erros de domínio virando JSON com message e o pacote ia servindo ao service de IA." width="100%">
</picture>

| Camada | Pasta | Responsabilidade |
|---|---|---|
| Router | `backend/app/routers/` | Rotas HTTP, status e autenticação (`Depends`) |
| Schema | `backend/app/schemas/` | Valida a entrada e monta o JSON em camelCase |
| Service | `backend/app/services/` | Regras de negócio; lança erros de domínio |
| Repository | `backend/app/repositories/` | SQL e sessão |
| Model | `backend/app/models/` | Tabelas SQLAlchemy |
| IA | `backend/app/ia/` | Cofre de chaves, SSRF, contexto, verificação, pesquisa, leitura de PDF |

### Módulos e status

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/modulos-dark.svg">
  <img src="docs/assets/modulos-light.svg" alt="Doze módulos com status: onze existem na main ou na dev, e conectar banco é apenas um preview." width="100%">
</picture>

Mais detalhes: [`docs/arquitetura.md`](docs/arquitetura.md) · modelo de dados e rotas em [`docs/api.md`](docs/api.md).

<a id="assistente"></a>

## Assistente de IA

O usuário pergunta; o **servidor** monta o contexto financeiro (12 meses de resumo, até 500 lançamentos,
planos e meta, **sem nome, e-mail nem id**), chama o provedor com a chave dele e **verifica os números**.

<div align="center">
<img src="docs/assets/gifs/chat-verificacao.gif" alt="Animação de uma pergunta ao assistente em nove passos: o navegador envia a pergunta; a API aplica o limite e decifra a chave; lê os dados no banco; chama o provedor com contexto e pergunta; recebe a resposta com chaves no lugar dos valores; troca cada chave pelo valor que calculou; se algo não confere, bloqueia o texto do modelo; salva o que foi exibido e devolve a resposta com o selo de verificação." width="460">
<br><sub>Pergunta com verificação de valores em reais.</sub>
</div>

| Regra da verificação | Efeito |
|---|---|
| O modelo cita números por **chave** (`{{despesas_2026_03}}`) | O servidor troca pela quantia que **ele** calculou |
| Valor em R$ solto que o servidor não calculou nem veio na pergunta | A resposta é **bloqueada**; o usuário vê só os valores do sistema (**falha fechada**) |
| Marcação malformada, chave inexistente | Bloqueia |
| Dentro de `<simulacao>` | Não é verificado; sai rotulado como hipotético |
| Percentual solto | Não bloqueia |

### Pesquisa na internet, decidida pela IA

<div align="center">
<img src="docs/assets/gifs/chat-pesquisa.gif" alt="Animação da pesquisa na internet em dez passos: a IA responde com um pedido de busca; o servidor valida a consulta e recusa se repetir dado do usuário, confere o limite de vinte por dia, faz uma segunda chamada só com a consulta, remove links, acrescenta data e fontes, salva e devolve a resposta com aviso." width="460">
<br><sub>A busca sai só com a consulta: sem os seus dados e sem o histórico.</sub>
</div>

> Só o provedor **Google** pesquisa hoje (ferramenta `google_search` do Gemini). Com Anthropic, OpenAI ou
> genérico, o pedido de busca é apenas removido do texto. A resposta pesquisada **não** passa pela
> verificação de R$ (os números vêm da internet) e leva data, fontes e aviso.

<details>
<summary><b>🔍 Diagramas completos e limites do chat</b></summary>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/sequencia-chat-verificacao-dark.svg">
  <img src="docs/assets/sequencia-chat-verificacao-light.svg" alt="Sequência do chat com verificação entre navegador, API, PostgreSQL e provedor de IA." width="100%">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/sequencia-chat-pesquisa-dark.svg">
  <img src="docs/assets/sequencia-chat-pesquisa-light.svg" alt="Sequência da pesquisa na internet entre navegador, API, PostgreSQL e provedor de IA." width="100%">
</picture>

| Limite | Valor |
|---|---|
| Perguntas | 10 por minuto por usuário |
| Pesquisas na internet | 20 por dia por usuário |
| Teste de chave | 5 por minuto (prazo de 10 s) |
| Prazo da resposta | 60 s (pesquisa também 60 s) |
| Histórico enviado ao modelo | últimas 10 mensagens |
| Retenção do histórico | 12 meses; o usuário pode apagar quando quiser |

Todos os limites são **em memória, por processo**: com mais de uma instância o limite efetivo é maior.

</details>

<a id="importacao"></a>

## Importação de extrato em PDF

> **Ainda não testada com o Gemini real nem com PDF de banco real.** Está na `main`; em produção depende do deploy da API.

O usuário escolhe se o PDF é extrato de conta ou fatura de cartão, autoriza o envio e **revisa uma prévia
antes de qualquer gravação**.

<div align="center">
<img src="docs/assets/gifs/importacao-pdf.gif" alt="Animação da importação em doze passos: o navegador envia o PDF como corpo da requisição; a API confere consentimento, provedor e limite diário, lê o PDF em memória, remove CPF, CNPJ, conta, cartão, e-mail e nome, pede à IA a lista de movimentações, descarta o que não tem o valor no PDF, marca repetidos e devolve uma prévia sem gravar; depois da revisão, a confirmação grava tudo ou nada." width="460">
<br><sub>Do PDF aos lançamentos, com revisão. Nada é gravado até confirmar; o PDF não é guardado.</sub>
</div>

| Barreira | Regra |
|---|---|
| Consentimento | Exigido a cada leitura (`consentimento=true`) |
| Limite | 10 leituras por dia por usuário, conferido **antes** de ler o corpo |
| Arquivo | 5 MB, assinatura `%PDF-`, até 20 páginas e 120.000 caracteres; com senha, escaneado ou sem texto é recusado |
| Minimização | CPF, CNPJ, agência, conta, cartão, e-mail e nome do titular viram `[removido]`. **Não é anonimização**: nomes de lojas e de terceiros (ex.: Pix) permanecem |
| Conferência | Um item só entra se o **valor aparece no texto do PDF**; saída da IA fora do formato invalida tudo |
| Revisão | Repetidos, pagamento de fatura, estorno e transferência vêm **desmarcados** com selo; até 300 itens |
| Gravação | `POST /importacao/confirmar`: **todos ou nenhum**, numa transação |

<details>
<summary><b>🔍 Diagrama completo da importação</b></summary>

<br>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/sequencia-importacao-dark.svg">
  <img src="docs/assets/sequencia-importacao-light.svg" alt="Sequência da importação em doze passos entre navegador, API, PostgreSQL e provedor de IA." width="100%">
</picture>

</details>

<a id="seguranca"></a>

## Segurança e privacidade

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/seguranca-dark.svg">
  <img src="docs/assets/seguranca-light.svg" alt="Doze barreiras de segurança, da mais externa à mais interna." width="100%">
</picture>

| Garantia | Como |
|---|---|
| Chave de IA nunca exposta | Cifrada com Fernet (com rotação); a API devolve só os 4 últimos caracteres; não vai a log nem a mensagem de erro |
| Provedor não alcança a rede interna | HTTPS, IP público validado **a cada chamada**, sem redirecionamento nem proxy, resposta ≤ 2 MiB |
| Consentimento revogável | Apagar a configuração de IA apaga a chave e revoga o consentimento |
| Dado do outro usuário não vaza | Lançamento alheio responde 404; Root não acessa dados financeiros |
| Excluir conta é de verdade | Pede a senha (5 tentativas/min) e apaga tudo numa transação |

> **Limites que o projeto reconhece:** token no `localStorage` e sem refresh; limitadores em memória;
> `JWT_KEY` e `ROOT_INITIAL_PASSWORD` precisam ser definidos em produção; a remoção de identificação do
> extrato é por padrões de texto. Em [`docs/processo-do-sistema.md`](docs/processo-do-sistema.md).

<a id="status"></a>

## Status por funcionalidade

Legenda: ✅ na `main` (produção) · 🚧 sem validação real · 📝 preview ou não implementado

| Funcionalidade | Status | Observação |
|---|:-:|---|
| Cadastro, login, JWT, limite de login | ✅ | `harden-auth` |
| Receitas, despesas e categorias | ✅ | tipo fixo ou variável |
| Resumo mensal | ✅ | até 120 meses |
| Meta de aposentadoria | ✅ | uma por usuário |
| Carteira recomendada e planos de investimento | ✅ | catálogo semeado no banco |
| Provedor de IA próprio (chave cifrada, consentimento, teste) | ✅ | 4 tipos de provedor |
| Assistente com verificação de valores | ✅ | 904 testes passando em 2026-12-15 (registro do `CLAUDE.md`; **não reexecutado** para esta documentação) |
| Pesquisa na internet decidida pela IA | ✅ | só no provedor Google |
| Histórico do chat com retenção de 12 meses | ✅ | limpeza a cada 24 h |
| PWA instalável com cache offline de arquivos | ✅ | cache só de estáticos |
| Máscara de valor e data local nos lançamentos | ✅ | `2cf45bf`, `bfaa6cc` |
| Importação de extrato e fatura em PDF | 🚧 | na `main`; falta teste real (tarefa 10 do OpenSpec) |
| Exclusão da própria conta | ✅ | com senha, tudo numa transação |
| Recuperar senha por e-mail | 📝 | rota responde, mas não envia e-mail |
| Conectar banco (Open Finance) | 📝 | tela de preview, "Em breve" |

### Lacunas conhecidas (sem data definida)

- Testar a importação com PDF de banco e Gemini reais.
- Pesquisa na internet para Anthropic, OpenAI e genérico (hoje só Google).
- Envio de e-mail de recuperação de senha.
- Limitadores compartilhados entre instâncias (hoje em memória).

<a id="instalacao"></a>

## Instalação e comandos

> Comandos conferidos em `CLAUDE.md`, `DEPLOY.md`, `backend/README.md`, `backend/docker-compose.yml` e
> `frontend/finance-control/package.json`. **Não foram reexecutados** para escrever este README.

**Pré-requisitos:** Python 3.12+ (no Windows, use `py -3.13`: o `python` do PATH pode ser o atalho da
Microsoft Store), Node.js (o Netlify usa 22), Docker.

**1. Banco local** (Postgres + pgvector em `127.0.0.1:5434`):

```bash
cd backend
docker compose up -d
```

**2. API** (porta 5188; as migrations e os dados padrão rodam sozinhos na subida):

```bash
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
copy .env.example .env     # preencha DATABASE_URL (ver docker-compose.yml) e JWT_KEY (32+ caracteres)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 5188
```

Documentação interativa em `http://localhost:5188/docs`. Sem `IA_CHAVES_CRIPTOGRAFIA` válida, só a IA fica
desligada. Para gerar as chaves, veja `backend/.env.example`. **Defina `ROOT_INITIAL_PASSWORD`** antes de
publicar.

**3. Frontend** (porta 4200; em desenvolvimento aponta para a API na porta 5188 do mesmo host):

```bash
cd frontend/finance-control
npm ci
npm start
```

**Testes:**

```bash
cd backend
.\.venv\Scripts\python.exe -m pytest          # backend
cd ../frontend/finance-control
npm test                                      # frontend (Vitest)
```

**Publicar** (Neon + Render + hospedagem estática): siga [`DEPLOY.md`](DEPLOY.md). Build de produção do
frontend: `API_URL=https://<sua-api>.onrender.com/api npm run build:prod`.

### Estrutura de pastas

```
backend/
  app/            routers · services · repositories · models · schemas · ia · dependencies.py
  migrations/     Alembic
  tests/          unit · integration · e2e
frontend/finance-control/
  src/app/        core · features · layout · shared
openspec/changes/ specs e tarefas de cada mudança
docs/             esta documentação (processo, arquitetura, api, adr, assets)
```

<a id="desenvolvimento"></a>

## Fluxo de desenvolvimento

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/desenvolvimento-dark.svg">
  <img src="docs/assets/desenvolvimento-light.svg" alt="Spec aprovada, testes, código, commit na dev, pull request da dev para a main e deploy." width="100%">
</picture>

- Branches `main` (produção) e `dev` (dia a dia); **nunca commitar na `main`**.
- Commits em inglês, Conventional Commits.
- Mudança de comportamento começa por **spec aprovada** em `openspec/changes/`.
- CI: GitHub Actions (`.github/workflows/ci.yml`): lint e testes do backend, conferência do `requirements.lock`, build da imagem, testes e build do frontend.
- Gatilho do deploy: **a definir** (não está no repositório).

<a id="documentacao"></a>

## Documentação e pendências

| Documento | Conteúdo |
|---|---|
| [`docs/processo-do-sistema.md`](docs/processo-do-sistema.md) | Atores, fluxos passo a passo, limites, barreiras e pendências, com a fonte de cada afirmação |
| [`docs/arquitetura.md`](docs/arquitetura.md) | Topologia, camadas, módulos, modelo de dados, segurança, ambientes |
| [`docs/api.md`](docs/api.md) | Rotas, corpos, regras e status HTTP |
| [`docs/adr/`](docs/adr/README.md) | Oito decisões de arquitetura, reconstruídas do código e das specs |
| [`docs/assets/`](docs/assets/README.md) | Design system, ícones, diagramas e GIFs; [`generator/`](docs/assets/generator/README.md) regera tudo |

<details>
<summary><b>📌 Decisões pendentes do projeto</b></summary>

<br>

| Decisão | O que falta |
|---|---|
| Gatilho do deploy (Render e hospedagem) | Não está no repositório; confirmar no painel |
| Importação de PDF na produção | Deploy da API e teste com dado real |
| Limitadores em memória | Definir se viram Redis ou tabela ao escalar |
| Pesquisa para outros provedores | Só o adaptador do Google implementa |
| Open Finance | Depende de participar do ecossistema do Banco Central |
| Licença | Não há arquivo de licença no repositório |

</details>
