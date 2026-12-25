# Finance Control API

API em FastAPI (Python 3.12+) do Finance Control. Substitui o backend ASP.NET Core mantendo o mesmo
contrato HTTP (JSON em camelCase, enums como inteiros) e o mesmo banco PostgreSQL.

## Estrutura

```
app/
├── main.py            # criação da app, CORS e handlers de erro
├── config.py          # settings (variáveis de ambiente)
├── database.py        # engine/sessão assíncronas
├── bootstrap.py       # aplica migrations + dados padrão na subida
├── seeds.py           # categorias, carteiras modelo e usuário Root
├── dependencies.py    # autenticação, roles e montagem dos services
├── security.py        # bcrypt + JWT
├── models/            # SQLAlchemy (mesmas tabelas/colunas do schema legado)
├── schemas/           # Pydantic (contrato da API)
├── repositories/      # acesso a dados
├── services/          # regras de negócio
└── routers/           # endpoints REST
migrations/            # Alembic (versions/, env.py)
tests/                 # unit/, integration/, e2e/
```

## Rodando localmente

```bash
python -m venv .venv && .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env                              # preencha DATABASE_URL e JWT_KEY
uvicorn app.main:app --reload --port 5188         # mesma porta do backend anterior
```

Documentação interativa: <http://localhost:5188/docs>.

### Chave de criptografia da IA (opcional)

`IA_CHAVES_CRIPTOGRAFIA` guarda a(s) chave(s) que protegem as chaves de API de IA cadastradas pelos
usuários. Sem ela, **só a funcionalidade de IA fica desligada**; o resto da API funciona.

```bash
# gera uma chave; cole o resultado em IA_CHAVES_CRIPTOGRAFIA no .env
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Aceita várias chaves separadas por vírgula: a primeira cifra e todas decifram, o que permite trocar
a chave sem perder o que já foi guardado. Se alguma chave da lista for inválida, a IA fica desligada.
Nunca versione a chave real.

### Banco de dados

Ao subir, a API roda `alembic upgrade head` (dentro do lifespan, sem passo manual) e insere os dados
padrão (categorias, carteiras modelo e o usuário Root) que ainda não existirem. Nada que já exista é
alterado pelos seeds, então o mesmo comando funciona num banco novo e no banco legado (criado pelo
EF Core, já marcado na baseline via `alembic stamp head`): o schema é idêntico e os hashes de senha
(BCrypt.Net) continuam válidos, sem reset.

Mudanças de schema a partir de agora passam por migration:

```bash
# depois de alterar um model em app/models/
alembic revision --autogenerate -m "descrição da mudança"
# revisar o arquivo gerado em migrations/versions/ antes de aplicar —
# o autogenerate não captura bem tipos customizados (ex.: IntEnumColumn)
alembic upgrade head
```

#### Subindo um Postgres local (com pgvector)

```bash
docker compose up -d   # sobe Postgres 16 + extensão pgvector em 127.0.0.1:5434
```

Porta `5434` (não a `5432` padrão) para não colidir com outro PostgreSQL já instalado/rodando na
máquina. Ajuste `DATABASE_URL` no `.env` de acordo se mudar a porta no `docker-compose.yml`.
Usuário/senha/banco padrão: `finance` / `finance` / `FinanceControl` (só para dev local).

## Testes

```bash
pytest                     # tudo
pytest tests/unit          # unitários (repositórios mockados)
pytest tests/integration   # API + banco (SQLite preparado pelo bootstrap)
pytest tests/e2e           # jornadas completas pela API
```

### Verificações do CI, rodando localmente

O CI (`.github/workflows/ci.yml`) roda estes comandos em todo PR; rode-os antes de abrir um:

```bash
ruff check app tests
ruff format --check app tests   # para corrigir: ruff format app tests
pytest                          # inclui a trava do contrato da API
```

**Contrato da API.** `tests/contract/openapi.json` é o OpenAPI publicado. Se uma mudança de rota ou de
campo foi de propósito, atualize o arquivo e commite a diferença junto com o código:

```bash
UPDATE_OPENAPI=1 pytest tests/contract      # PowerShell: $env:UPDATE_OPENAPI=1; pytest tests/contract
```

**Dependências travadas.** A imagem Docker instala `requirements.lock` (versões exatas e hashes). Depois de
mudar dependências no `pyproject.toml`, regenere o lock **no Linux** (ele inclui pacotes que só existem
fora do Windows, como `uvloop`); com Docker, a partir da pasta `backend`:

```bash
docker run --rm -v "$PWD:/src:ro" -v "$PWD/_out:/out" python:3.13-slim sh -c \
  'mkdir /w && cp /src/pyproject.toml /w/ && cp -r /src/app /w/app && cd /w && pip install -q pip-tools && \
   pip-compile --quiet --generate-hashes --strip-extras --output-file=requirements.lock pyproject.toml && cp requirements.lock /out/'
mv _out/requirements.lock requirements.lock && rmdir _out
```

O CI falha se o lock estiver diferente do que o `pyproject.toml` pede. As dependências de
desenvolvimento (`.[dev]`) não entram no lock.

## Rotas

Todas sob `/api`. Públicas: `auth/*`. As demais exigem `Authorization: Bearer <token>`.
`GET /usuarios` exige Root.

`auth`, `categorias`, `dashboard/resumo-mensal`, `despesas`, `receitas`, `investimentos/recomendacao`,
`planos-investimento` (+ `/{id}/recomendacao`), `usuarios`, `ia/provedor` (+ `/teste`), `ia/chat`
(+ `/historico`), `meta-aposentadoria`.

Erros de domínio respondem `{"message": "..."}`; erro de validação do corpo responde `422` com
`message` e a lista `errors`. Nas rotas abaixo, o usuário é sempre o do token: não há id de usuário na
URL, e um usuário nunca alcança os dados de outro.

### Provedor de IA

Cada usuário cadastra o **próprio** provedor de IA (a chave é dele; o sistema não oferece chave do
operador). Só existe uma configuração por usuário. Todas as rotas exigem token e respondem `503`
(`"A IA está indisponível neste ambiente."`) se `IA_CHAVES_CRIPTOGRAFIA` estiver ausente ou inválida
(ver "Chave de criptografia da IA"); o resto da API segue normal.

| Rota | O que faz |
|---|---|
| `POST /api/ia/provedor` | Cadastra a configuração. `201`. |
| `GET /api/ia/provedor` | Consulta a configuração, sem a chave. `200`. |
| `PUT /api/ia/provedor` | Substitui **todos** os campos. `200`. |
| `DELETE /api/ia/provedor` | Remove a configuração e apaga a chave cifrada (revoga o consentimento). `204`. |
| `POST /api/ia/provedor/teste` | Pede ao provedor que valide a chave cadastrada (até 10 s). `200`. |

Corpo do `POST` e do `PUT` (JSON em camelCase):

| Campo | Regra |
|---|---|
| `provedor` | Inteiro: `0` Anthropic, `1` Google, `2` OpenAI, `3` Genérico. Outro valor responde `422`. |
| `modelo` | Obrigatório, até 200 caracteres. No Google só aceita letras, números, ponto, hífen e sublinhado. |
| `chaveApi` | Obrigatória, até 500 caracteres, não pode ser só espaços. |
| `consentimento` | Precisa ser `true`; senão `422` e nada é guardado. Exigido de novo no `PUT`. |
| `enderecoBase` | Obrigatório no Genérico; **proibido** nos outros (`422`). |

```bash
curl -X POST http://localhost:5188/api/ia/provedor \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"provedor": 0, "modelo": "<modelo-do-provedor>", "chaveApi": "<chave-de-api>", "consentimento": true}'
```

A resposta nunca traz a chave. Traz `provedor`, `modelo`, `enderecoBase`, `consentimentoEm`,
`atualizadoEm` e `chaveFinal4` (os 4 últimos caracteres da chave, para reconhecê-la; vazio se a chave
tiver menos de 8 caracteres).

```bash
curl http://localhost:5188/api/ia/provedor -H "Authorization: Bearer <TOKEN>"
```

```bash
curl -X PUT http://localhost:5188/api/ia/provedor \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"provedor": 2, "modelo": "<modelo-do-provedor>", "chaveApi": "<chave-de-api>", "consentimento": true}'
```

```bash
curl -X POST http://localhost:5188/api/ia/provedor/teste -H "Authorization: Bearer <TOKEN>"
```

```bash
curl -X DELETE http://localhost:5188/api/ia/provedor -H "Authorization: Bearer <TOKEN>"
```

| Resposta | Quando |
|---|---|
| `200` / `201` / `204` | Sucesso. No teste: `{"sucesso": true, "mensagem": "O provedor aceitou a chave."}`. |
| `400` | Já existe configuração (`POST`); endereço do provedor Genérico recusado (sem HTTPS, ou que resolve para a rede interna); no teste, o provedor recusou a chave ou o pedido (ex.: modelo inexistente). |
| `401` | Sem token válido. |
| `404` | Sem configuração cadastrada (`GET`, `PUT`, `DELETE`, teste). |
| `422` | Campo ausente ou inválido, `consentimento` diferente de `true`, `provedor` desconhecido, ou `enderecoBase` ausente no Genérico / presente nos outros. |
| `429` | Mais de 5 testes de chave por minuto por usuário (em memória: vale por processo). Responde com `Retry-After`; o provedor não é chamado. |
| `502` | No teste, o provedor está indisponível, não respondeu em 10 s ou informou limite de uso atingido. |
| `503` | A IA está desligada neste ambiente. |

**Provedores aceitos.** Anthropic, Google e OpenAI usam o endereço oficial de cada um, definido pelo
sistema. O **Genérico** serve qualquer serviço que aceite o formato de requisição da OpenAI (por
exemplo OpenRouter, Groq, Mistral): o usuário informa o `enderecoBase`. Esse endereço precisa ser
HTTPS e não pode resolver para a rede interna do servidor (loopback, redes privadas, link-local,
metadados de nuvem); serviços locais, como Ollama em `localhost`, não são aceitos. A checagem roda no
cadastro, no teste e a cada uso, e redirecionamentos para endereço interno não são seguidos.

**Aviso de privacidade.**

- Ao usar o chat, os dados financeiros do usuário (ver "Chat com o assistente") e a pergunta são
  enviados **ao provedor que ele escolheu**, sob os termos e a política de privacidade desse
  provedor, que o sistema não controla. Por isso o cadastro exige `consentimento: true`, e trocar o
  provedor, o modelo ou o endereço (`PUT`) exige confirmar de novo.
- Remover a configuração revoga o consentimento: o chat deixa de funcionar até novo cadastro.
- A chave de API é cifrada em repouso com `IA_CHAVES_CRIPTOGRAFIA` (uma cópia do banco sozinha não a
  revela), só é decifrada na hora da chamada ao provedor e nunca volta em resposta, mensagem de erro
  ou log. O sistema também não registra em log o conteúdo dos lançamentos enviados nem o texto das
  conversas.
- No provedor Genérico, a chave é enviada ao endereço que o próprio usuário informou: só use um
  serviço em que ele confie.

### Meta de aposentadoria

Cada usuário tem no máximo uma meta, usada pelo assistente do chat. Todas as rotas exigem token.

| Rota | O que faz |
|---|---|
| `POST /api/meta-aposentadoria` | Cadastra a meta. `201`. |
| `GET /api/meta-aposentadoria` | Consulta a meta. `200`. |
| `PUT /api/meta-aposentadoria` | Substitui os três campos. `200`. Se algum for inválido, a meta anterior continua. |
| `DELETE /api/meta-aposentadoria` | Apaga a meta. `204`. |

Corpo do `POST` e do `PUT`:

| Campo | Regra |
|---|---|
| `dataNascimento` | Data `AAAA-MM-DD`, não pode ser futura. A idade atual, calculada em anos completos, precisa estar entre 18 e 80. |
| `idadeDesejada` | Inteiro, maior que a idade atual e no máximo 100. |
| `rendaMensalDesejada` | Maior que zero, até 2 casas decimais. |

```bash
curl -X POST http://localhost:5188/api/meta-aposentadoria \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"dataNascimento": "1990-05-15", "idadeDesejada": 55, "rendaMensalDesejada": 8000.00}'
```

A resposta traz `dataNascimento`, `idadeDesejada`, `rendaMensalDesejada`, `atualizadoEm` e
`idadeAtual`, que o servidor calcula na hora a partir da data de nascimento (não é guardada).

```bash
curl http://localhost:5188/api/meta-aposentadoria -H "Authorization: Bearer <TOKEN>"
```

```bash
curl -X PUT http://localhost:5188/api/meta-aposentadoria \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"dataNascimento": "1990-05-15", "idadeDesejada": 60, "rendaMensalDesejada": 9500.50}'
```

```bash
curl -X DELETE http://localhost:5188/api/meta-aposentadoria -H "Authorization: Bearer <TOKEN>"
```

| Resposta | Quando |
|---|---|
| `200` / `201` / `204` | Sucesso. |
| `400` | Já existe meta (`POST`): use o `PUT`. |
| `401` | Sem token válido. |
| `404` | Sem meta cadastrada (`GET`, `PUT`, `DELETE`). |
| `422` | Data no futuro, idade atual fora de 18–80, idade desejada menor ou igual à atual ou acima de 100, renda menor ou igual a zero ou com mais de 2 casas, ou campo ausente. A `message` diz a regra violada. |

### Chat com o assistente

Perguntas em texto a um assistente de IA especialista em finanças pessoais, com foco em ajudar o
usuário a se aposentar sem precisar trabalhar o quanto antes. Usa o provedor cadastrado pelo próprio
usuário (ver "Provedor de IA"). O assistente **só lê** os dados do usuário: não cria, altera nem apaga
nada. Dá orientação educativa, não indica ativo ou produto específico e não promete rentabilidade.
Todas as rotas exigem token e respondem `503` com a IA desligada.

| Rota | O que faz |
|---|---|
| `POST /api/ia/chat` | Envia uma pergunta e devolve a resposta. Limite de 10 por minuto por usuário. |
| `GET /api/ia/chat/historico` | Lista as mensagens mais recentes, da mais antiga para a mais nova. Parâmetro `limite`: 1 a 500, padrão 200 (fora disso, `422`). |
| `DELETE /api/ia/chat/historico` | Apaga todo o histórico do usuário. `204`, mesmo se já estiver vazio. |

```bash
curl -X POST http://localhost:5188/api/ia/chat \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"pergunta": "Quanto gastei de despesas no mes passado?"}'
```

`pergunta`: de 1 a 2.000 caracteres depois de remover espaços das pontas (vazia ou maior: `422`).
O exemplo está sem acento de propósito: no `curl` do Git Bash para Windows, um `-d` com acento
chegou à API fora de UTF-8 e ela respondeu `400` com `There was an error parsing the body` (causa
inferida: codificação dos argumentos do Windows). Com acento, use um arquivo (`-d @pergunta.json`,
salvo em UTF-8) ou um cliente HTTP que envie UTF-8.

A resposta (`200`) tem este formato (valores ilustrativos):

```json
{
  "resposta": "<texto do assistente>\n\nPeríodo considerado: <descricao>.",
  "verificada": true,
  "periodo": {"descricao": "<descricao>", "inicio": "AAAA-MM-DD", "fim": "AAAA-MM-DD", "truncado": false}
}
```

```bash
curl "http://localhost:5188/api/ia/chat/historico?limite=50" -H "Authorization: Bearer <TOKEN>"
```

```bash
curl -X DELETE http://localhost:5188/api/ia/chat/historico -H "Authorization: Bearer <TOKEN>"
```

O histórico é uma lista de `{"id", "papel", "conteudo", "criadoEm"}`, com `papel` inteiro: `0` usuário,
`1` assistente. Pergunta e resposta são gravadas juntas, e só quando há resposta para exibir.

| Resposta | Quando |
|---|---|
| `200` / `204` | Sucesso. |
| `400` | Sem provedor cadastrado (cadastre-o antes); o provedor recusou a chave (atualize a configuração) ou o pedido (ex.: modelo inexistente). |
| `401` | Sem token válido. |
| `422` | Pergunta vazia ou com mais de 2.000 caracteres; `limite` fora de 1–500. Nenhuma chamada ao provedor é feita. |
| `429` | Mais de 10 perguntas por minuto por usuário (em memória: vale por processo). Responde com `Retry-After`; o provedor não é chamado. |
| `502` | O provedor está indisponível, não respondeu em 30 s, devolveu resposta vazia ou informou limite de uso atingido. A pergunta não vai para o histórico. |
| `503` | A IA está desligada neste ambiente. |

**O que o assistente recebe a cada pergunta** (no bloco de sistema do provedor, só do usuário do
token):

- o resumo mensal dos últimos 12 meses (receitas, despesas fixas e variáveis, economizado e taxa de
  poupança);
- os lançamentos detalhados (data, tipo, categoria, descrição e valor), no máximo 500, dos mais
  recentes para os mais antigos: os dos últimos 3 meses ou, se a pergunta citar **um** mês ("em
  março", "março de 2025", "03/2025"), os desse mês. Menção ambígua (dois meses) usa os 3 meses;
- os totais do período detalhado, com despesas e receitas por categoria;
- os planos de investimento (nome, objetivo, perfil de risco, prazo, valor inicial, aporte mensal e
  taxa anual) e a meta de aposentadoria (idades e renda desejada), se existirem;
- as últimas 10 mensagens do histórico e a pergunta.

Se houver mais de 500 lançamentos no período, o assistente recebe só os 500 mais recentes e
`periodo.truncado` é `true`: `periodo` e o fim do texto da resposta ("Período considerado: ...")
informam a janela que esses lançamentos realmente cobrem. Textos digitados pelo usuário (descrições,
categorias, nomes de plano) vão como dado, com `{ } < >` trocados para não virarem instrução.

**O que o assistente NÃO recebe:** nome, e-mail ou id do usuário; senha, token de login e a chave de
API (a chave só vai no cabeçalho da chamada ao provedor); dados de qualquer outro usuário;
lançamentos fora da janela acima (deles só chegam os totais mensais do resumo). O assistente também
não tem como alterar dados.

**Verificação de valores e `verificada: false`.** O assistente cita valores dos dados do usuário por
marcadores `{{chave}}`, e o servidor troca cada marcador pelo valor que ele mesmo calculou. Depois,
todo valor em reais e todo percentual solto no texto precisa ser igual a um valor calculado pelo
servidor ou a um valor que está na pergunta. Valores dentro de `<simulacao>...</simulacao>` são
hipóteses pedidas pelo usuário: não são verificados e aparecem com o rótulo "Simulação, valores
hipotéticos que não são dados seus". Se um valor não confere, cita um marcador inexistente ou a
marcação vem malformada, a resposta é **bloqueada**:

- `verificada` vem `false` e `resposta` **não** traz o texto do assistente. Traz o aviso "Não consegui
  confirmar os números desta resposta, por isso não a exibo.", os valores citados que não conferem e
  os valores calculados pelo sistema (totais do mês corrente e do mês citado, e os marcadores
  usados).
- O status continua `200`: não é erro de rede, é a resposta substituída. O cliente deve exibir o
  texto recebido e destacar que os números não foram confirmados.
- É esse texto substituto que entra no histórico, nunca a saída crua do modelo.
- `verificada: true` quer dizer apenas que os valores em reais e percentuais citados batem com os
  calculados. Não garante que a análise ou a orientação estejam certas: a IA pode errar e as respostas
  não substituem um profissional financeiro habilitado.

**Retenção do histórico.** O histórico fica no servidor e só o próprio usuário o acessa. Mensagens
com mais de **12 meses** são apagadas automaticamente: a limpeza roda na subida da API e a cada 24
horas. O usuário pode apagar tudo antes disso (`DELETE /api/ia/chat/historico`), e a exclusão da
conta também apaga o histórico. Apagar o histórico não apaga o que o provedor de IA já recebeu: isso
segue a política dele.

### Excluir a própria conta

`DELETE /api/usuarios/{id}` apaga a conta e **todos** os dados dela, de forma **irreversível**:
receitas, despesas, categorias criadas pelo usuário, planos de investimento, configuração de IA
(incluindo a chave), histórico do chat e meta de aposentadoria. Categorias do sistema e dados de
outros usuários não são tocados. A exclusão é uma única transação: se algo falhar, nada é apagado.

O corpo é obrigatório e leva a senha atual. `{id}` precisa ser o do próprio usuário do token.

```bash
curl -X DELETE http://localhost:5188/api/usuarios/<id-do-usuario> \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"senha": "<senha-atual>"}'
```

| Resposta | Quando |
|---|---|
| `204` | Conta e dados apagados. O token deixa de valer: qualquer rota passa a responder `401`. |
| `400` | A senha não confere (nada é apagado). Não é `401` de propósito: o app trataria como sessão expirada. |
| `401` | Sem token válido, ou token de uma conta que já foi excluída. |
| `403` | `{id}` é de outro usuário (nem o Root exclui a conta de outro) ou o usuário é o **Root**, que não pode se excluir para o sistema não ficar sem administrador. |
| `422` | `senha` ausente ou vazia. |
| `429` | Mais de 5 tentativas por minuto (limite por usuário, em memória: vale por processo). Responde com `Retry-After`. |

O corpo em `DELETE` é aceito pelo servidor, mas alguns proxies e CDNs descartam o corpo desse
método: se a API for publicada atrás de um, confirme que a senha chega.

