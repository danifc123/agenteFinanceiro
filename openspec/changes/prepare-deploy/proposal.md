# Proposal

## Why

O sistema só roda na máquina do desenvolvedor. Para usar de qualquer lugar (inclusive no iPhone, com HTTPS e cache offline) ele precisa ser publicado, de preferência em planos gratuitos: banco Postgres (Neon), API (Render) e frontend estático (Cloudflare Pages, Vercel ou Netlify).

## What Changes

- O backend aceita a URL de banco no formato dos provedores (`postgresql://...?sslmode=require`) e a converte para o driver assíncrono, sem o dono precisar editar a URL.
- O Dockerfile respeita a porta `PORT` da hospedagem; um `render.yaml` descreve o serviço.
- A API avisa no log quando a senha inicial do Root é a padrão.
- O frontend lê o endereço da API em tempo de build (`API_URL`); sem a variável, mantém o comportamento de desenvolvimento (mesmo host, porta 5188). Rotas do Angular funcionam ao recarregar a página nas hospedagens.
- `DEPLOY.md` explica os passos e as variáveis.

**Não inclui**: criar as contas nos provedores, domínio próprio, CI/CD, migração dos dados de teste, e-mail de recuperação de senha.
