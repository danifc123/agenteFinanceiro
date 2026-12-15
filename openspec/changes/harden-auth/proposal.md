# Proposal

## Why

O login aceita tentativas ilimitadas (força bruta), o cadastro aceita senha de 1 caractere e o e-mail não é validado nem normalizado: `Ana@x.com` e `ana@x.com` viram duas contas. A conta Root nasce com uma senha padrão conhecida, o que agrava o primeiro ponto.

## What Changes

- O login passa a ter limite de 10 tentativas por minuto por e-mail (resposta 429 com `Retry-After`), contando também e-mails inexistentes para não revelar quais contas existem.
- O cadastro passa a exigir senha com 8 a 72 bytes, ao menos uma letra e um número. O login continua aceitando as senhas antigas.
- O e-mail passa a ser validado (formato) e normalizado (sem espaços nas pontas, minúsculas) no cadastro, no login e na recuperação de senha. A busca por e-mail ignora maiúsculas, para contas já existentes.

**Não inclui**: limite por IP (atrás de proxy todos teriam o mesmo IP), bloqueio persistente de conta, envio do e-mail de recuperação de senha, troca da senha padrão do Root.
