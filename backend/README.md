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

## Rotas

Todas sob `/api`. Públicas: `auth/*`. As demais exigem `Authorization: Bearer <token>`.
`GET /usuarios` exige Root.

`auth`, `categorias`, `dashboard/resumo-mensal`, `despesas`, `receitas`, `investimentos/recomendacao`,
`planos-investimento` (+ `/{id}/recomendacao`), `usuarios`.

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

