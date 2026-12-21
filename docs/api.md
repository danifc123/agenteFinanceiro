# API

> Derivada dos routers em `backend/app/routers/*.py` e dos schemas em `backend/app/schemas/*.py`
> (não foi gerada de `/openapi.json`; com a API rodando, a documentação interativa fica em
> `/docs`). A API é **privada**: não há instância pública para testar.

## Convenções

| Item | Regra | Origem |
|---|---|---|
| Prefixo | Tudo sob `/api`, exceto `GET /health` (resposta `{"status":"ok"}`) | `main.py` |
| JSON | **camelCase**; enums como **inteiros**; valores decimais como **número** (não string); datas em UTC | `schemas/base.py`, `models/enums.py` |
| Autenticação | `Authorization: Bearer <token>` (JWT HS256, 60 min). Rotas públicas: só `/auth/*` e `/health` | `dependencies.get_usuario_atual` |
| Erro de domínio | `{"message": "…"}` com o status da classe | `exceptions.py`, `main.py` |
| Erro de validação | 422 `{"message": "campo: motivo", "errors": [{"campo","mensagem"}]}` | `main._tratar_erro_validacao` |
| Limite excedido | 429 com cabeçalho `Retry-After` (segundos) | `exceptions.LimiteExcedido` |
| IA desligada | 503 nas rotas de IA e de importação quando `IA_CHAVES_CRIPTOGRAFIA` está ausente ou inválida | `dependencies.py` |
| Dono | Tudo que é do usuário usa **o id do token**; não há id de usuário na URL das rotas de IA, meta e importação | routers |

### Enums (inteiros)

| Enum | Valores |
|---|---|
| `tipoUsuario` | 0 Normal · 1 Root |
| `TipoCategoria` | 0 Receita · 1 Despesa |
| `tipo` do lançamento | 0 Fixo · 1 Variável (nulo = antigo, tratado como Variável) |
| `provedor` de IA | 0 Anthropic · 1 Google · 2 OpenAI · 3 Genérico |
| `objetivo` | 0 Reserva de emergência · 1 Médio prazo · 2 Aposentadoria (longo prazo) |
| `perfilRisco` | 0 Conservador · 1 Moderado · 2 Agressivo |
| `papel` (chat) | 0 Usuário · 1 Assistente |

## Autenticação — `/api/auth`

| Método e rota | Acesso | Corpo → resposta | Regras |
|---|---|---|---|
| `POST /auth/registro` | público | `{nome, email, senha}` → `{token, usuario}` (200) | E-mail normalizado e único (400 se já existe). Senha 8+ caracteres, ≤ 72 bytes, letra e número. Sempre Normal. |
| `POST /auth/login` | público | `{email, senha}` → `{token, usuario}` | 10 tentativas/min por e-mail (429); 401 `Email ou senha inválidos.` |
| `POST /auth/esqueci-senha` | público | `{email}` → `{mensagem}` | Resposta sempre igual. **Não envia e-mail** (não implementado). |

## Usuários — `/api/usuarios`

| Método e rota | Acesso | Descrição |
|---|---|---|
| `GET /usuarios` | Root | Lista todos os usuários. |
| `GET /usuarios/{id}` | o próprio ou Root | Obtém um usuário. |
| `PUT /usuarios/{id}` | o próprio ou Root | Atualiza o **nome** (`{nome}`). |
| `DELETE /usuarios/{id}` | só o próprio | Corpo `{senha}`; 204. 5 tentativas/min. Apaga a conta e **todos** os dados, numa transação. Root não se exclui nem exclui outro. |

## Categorias — `/api/categorias`

| Método e rota | Acesso | Descrição |
|---|---|---|
| `GET /categorias/sistema?tipo=` | logado | Categorias padrão. |
| `GET /categorias/minhas?tipo=` | logado | Categorias do usuário. |
| `GET /categorias/{id}` | dono (Root acessa qualquer) | Uma categoria. |
| `POST /categorias` | logado | `{nome (1–100), tipo}` → 201. |
| `PUT /categorias/{id}` | dono; do sistema só o Root | `{nome}`. |
| `DELETE /categorias/{id}` | dono | 204. Categoria do sistema nunca é excluída (400). |

## Receitas e despesas — `/api/receitas` e `/api/despesas`

Os dois recursos têm o mesmo contrato (um só código gera os dois routers: `criar_router_lancamentos`).

| Método e rota | Descrição |
|---|---|
| `GET /{recurso}?dataInicio=&dataFim=` | Lista do usuário, do mais recente ao mais antigo. |
| `GET /{recurso}/{id}` | Um lançamento; de outro usuário, 404. |
| `POST /{recurso}` | `{descricao (≤500), valor, data, tipo?, categoriaId?}` → 201 com cabeçalho `Location`. Categoria precisa ser do sistema ou do usuário (400). |
| `PUT /{recurso}/{id}` | Mesmo corpo do POST. |
| `DELETE /{recurso}/{id}` | 204. |

Resposta: `{id, descricao, valor, data, dataCriacao, tipo, categoriaId, categoriaNome, usuarioId}`.

## Dashboard — `/api/dashboard`

| Método e rota | Descrição |
|---|---|
| `GET /dashboard/resumo-mensal?ultimosMeses=12` | `ultimosMeses` de 1 a 120. Lista `{ano, mes, totalReceitas, totalDespesas, totalDespesasFixas, totalDespesasVariaveis, economizado}`; meses sem lançamento são omitidos. |

## Meta de aposentadoria — `/api/meta-aposentadoria`

Uma por usuário; sem id na URL.

| Método e rota | Descrição |
|---|---|
| `GET` | Meta com `idadeAtual` calculada hoje; 404 se não houver. |
| `POST` | `{dataNascimento, idadeDesejada, rendaMensalDesejada}` → 201. 400 se já existe. |
| `PUT` | Substitui os três campos; se inválido, a anterior continua. |
| `DELETE` | 204. |

Regras (422): nascimento não pode ser futuro; idade atual entre 18 e 80; desejada > atual e ≤ 100; renda > 0.

## Investimentos — `/api/investimentos` e `/api/planos-investimento`

| Método e rota | Descrição |
|---|---|
| `POST /investimentos/recomendacao` | `{perfilRisco, objetivo, prazoAnos, valorInicial, aporteMensal}` → carteira modelo com `alocacoes[]` por classe de ativo. 400 se prazo < 1 ou sem valor/aporte; 404 se não há carteira compatível. |
| `GET /planos-investimento` | Planos do usuário. |
| `GET /planos-investimento/{id}` | Um plano. |
| `GET /planos-investimento/{id}/recomendacao` | Recomendação de carteira para o plano salvo. |
| `POST /planos-investimento` | `{nome?, objetivo, perfilRisco, prazoAnos, valorInicial, aporteMensal, taxaAnual}` → 201. É assim que uma proposta do assistente vira plano (ação do usuário). |

## Provedor de IA — `/api/ia/provedor`

Sempre sobre o usuário do token. Exige IA habilitada no ambiente (senão 503).

| Método e rota | Descrição |
|---|---|
| `GET /ia/provedor` | Configuração **sem a chave**: `{provedor, modelo, enderecoBase, chaveFinal4, consentimentoEm, atualizadoEm}`; 404 se não houver. |
| `POST /ia/provedor` | `{provedor, modelo, chaveApi, consentimento: true, enderecoBase?}` → 201. Uma por usuário (400 se já existe). `enderecoBase` só no provedor Genérico (HTTPS, IP público). |
| `PUT /ia/provedor` | Substitui tudo; exige o consentimento de novo. |
| `DELETE /ia/provedor` | 204. Apaga a chave cifrada e **revoga o consentimento**. |
| `POST /ia/provedor/teste` | Testa a chave no provedor (até 10 s; 5/min). `{sucesso, mensagem}`; 400 se recusada. |

## Assistente — `/api/ia/chat`

| Método e rota | Descrição |
|---|---|
| `POST /ia/chat` | `{pergunta}` (1–2000 caracteres). 10/min por usuário. Resposta: `{resposta, verificada, periodo, propostaPlano, pesquisaNaInternet, consultaPesquisada, fontes[{titulo,url}], sugestoesBusca}`. `verificada: false` = os números não puderam ser confirmados e a resposta foi **substituída** pelos valores do sistema. `periodo` é nulo em pesquisa na internet. `sugestoesBusca` é HTML do Google, para exibir isolado. |
| `GET /ia/chat/historico?limite=` | Mensagens mais recentes em ordem cronológica (padrão 200, máx. 500). Funciona com a IA desligada. |
| `DELETE /ia/chat/historico` | 204. Apaga todo o histórico do usuário. |

Erros típicos do chat: 400 sem provedor cadastrado; 400 chave recusada (`ChaveRecusada`); 429 limite;
502 limite do provedor ou provedor indisponível/prazo (60 s).

## Importação de extrato — `/api/importacao` (somente na branch `dev`)

| Método e rota | Descrição |
|---|---|
| `POST /importacao/extrato?origem=conta\|cartao&consentimento=true` | **Corpo = o PDF** (`Content-Type: application/pdf`, até 5 MB, 20 páginas, não multipart). Resposta `{itens[{data, descricao, valor, natureza, tipo, categoriaId, marcado, possivelRepetido, selo}]}` (até 300). **Não grava nada.** 10 leituras/dia. 400 com mensagem do motivo (sem consentimento, sem provedor, não é PDF, com senha, sem texto, grande demais, nada encontrado); 502 se a IA não responder no formato. |
| `POST /importacao/confirmar` | `{itens[{data, descricao, valor, natureza, tipo, categoriaId?}]}` (1–300). Grava como receitas e despesas, **todos ou nenhum**. `{despesas, receitas}` (201). |

`selo`: `estorno`, `pagamento_fatura` ou `transferencia`. Itens com selo ou repetidos vêm com
`marcado: false`.

## Tabela de status HTTP

| Status | Quando |
|---|---|
| 200 / 201 / 204 | sucesso (201 em criação; 204 em remoção) |
| 400 | regra de negócio (`ErroNegocio`), inclusive consentimento, provedor ausente e PDF inválido |
| 401 | sem token, token inválido/expirado, usuário apagado, ou login errado |
| 403 | acesso a recurso de outro usuário ou rota de Root |
| 404 | não encontrado (inclui lançamento de outro usuário) |
| 422 | validação de campo ou regra dependente de data (meta) |
| 429 | limite de uso, com `Retry-After` |
| 502 | provedor de IA: limite da conta, indisponível, prazo |
| 503 | IA desligada neste ambiente |
