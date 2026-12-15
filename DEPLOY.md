# Publicar o Finance Control (planos gratuitos)

Três peças: **banco Postgres** (Neon), **API** (Render) e **frontend** (Cloudflare Pages, Vercel ou Netlify).
Os limites dos planos grátis mudam; confira cada página de preços antes de começar.

## Antes de tudo

- Gere os segredos (não os versione, não os cole em chats):
  ```bash
  python -c "import secrets; print(secrets.token_urlsafe(48))"                                   # JWT_KEY (o Render gera sozinho)
  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"      # IA_CHAVES_CRIPTOGRAFIA
  ```
- Escolha uma senha forte para o Root (`ROOT_INITIAL_PASSWORD`). Ela só vale na **primeira** subida
  com o banco vazio; para trocar depois, use a tela de conta do Root.

## 1. Banco (Neon)

1. Crie um projeto no Neon e copie a *connection string* (`postgresql://...?sslmode=require`).
2. Use-a como está em `DATABASE_URL`: a API converte para o driver assíncrono sozinha.
3. As migrations e os dados padrão rodam na primeira subida da API.

## 2. API (Render)

1. No Render: **New → Blueprint** e aponte para este repositório (o `render.yaml` descreve o serviço).
2. Preencha as variáveis pedidas:

| Variável | Valor |
|---|---|
| `DATABASE_URL` | string do Neon |
| `IA_CHAVES_CRIPTOGRAFIA` | chave Fernet (vazia desliga só a IA) |
| `ROOT_INITIAL_PASSWORD` | senha forte do Root |
| `CORS_ORIGINS` | lista JSON com o endereço do frontend, ex.: `["https://finance-control.pages.dev"]` |
| `JWT_KEY` | gerada pelo Render |

3. Depois do deploy, abra `https://<sua-api>.onrender.com/health`: deve responder `{"status":"ok"}`.
4. No plano grátis o serviço dorme após ~15 min sem uso; o primeiro acesso depois disso demora cerca de 30 s.

## 3. Frontend (Cloudflare Pages, Vercel ou Netlify)

- Diretório do projeto: `frontend/finance-control`
- Comando de build: `npm ci && npm run build:prod`
- Diretório de saída: `dist/finance-control/browser`
- Variável de build: `API_URL=https://<sua-api>.onrender.com/api`

No Netlify, o `netlify.toml` da raiz já define base, build, saída e Node 22: só falta a variável `API_URL` (escopo *Builds*).

`_redirects` (Netlify/Cloudflare) e `vercel.json` (Vercel) já fazem as rotas do Angular funcionarem ao recarregar a página.
Se o endereço do frontend mudar, atualize `CORS_ORIGINS` na API.

## 4. Instalar no iPhone

Abra o endereço HTTPS do frontend no **Safari** → Compartilhar → **Adicionar à Tela de Início**.
Com HTTPS, o service worker ativa o cache offline do app.

## Conferência rápida

- [ ] `/health` da API responde 200
- [ ] Cadastro e login funcionam no frontend publicado (se der erro de CORS, revise `CORS_ORIGINS`)
- [ ] A senha do Root não é a padrão (o log da API avisa quando é)
- [ ] Os segredos estão só nas variáveis do provedor, nunca no repositório

## Fora deste guia

Domínio próprio, CI/CD, backup do banco e e-mail de recuperação de senha.
