# Spec Delta

## Purpose

Permite publicar o Finance Control em hospedagens comuns com configuração só por variáveis de ambiente.

## ADDED Requirements

### Requirement: URL de banco no formato do provedor
O sistema SHALL aceitar `DATABASE_URL` começando com `postgres://` ou `postgresql://` e convertê-la para `postgresql+asyncpg://`, trocando o parâmetro `sslmode` por `ssl` e descartando `channel_binding`. URLs `sqlite` e `postgresql+asyncpg` já corretas SHALL permanecer como estão.

#### Scenario: URL do Neon
- **GIVEN** `postgresql://u:p@host/db?sslmode=require&channel_binding=require`
- **WHEN** a configuração é carregada
- **THEN** a URL usada é `postgresql+asyncpg://u:p@host/db?ssl=require`

#### Scenario: URL já no formato do driver
- **GIVEN** `postgresql+asyncpg://u:p@host/db`
- **WHEN** a configuração é carregada
- **THEN** a URL não muda

### Requirement: Porta da hospedagem
O contêiner da API SHALL escutar na porta da variável `PORT`, ou 5188 se ela não existir.

### Requirement: Aviso de senha padrão do Root
Na subida, se `ROOT_INITIAL_PASSWORD` tiver o valor padrão, o sistema SHALL registrar um aviso no log, sem imprimir a senha.

#### Scenario: Senha padrão
- **WHEN** a API sobe sem `ROOT_INITIAL_PASSWORD` definida
- **THEN** o log contém um aviso mencionando `ROOT_INITIAL_PASSWORD` e não contém o valor da senha

### Requirement: Endereço da API definido no build
O frontend SHALL usar `API_URL`, informada no build de produção, como endereço da API; sem ela, SHALL usar o host da página na porta 5188.

#### Scenario: Build de produção
- **GIVEN** `API_URL=https://api.exemplo.com/api`
- **WHEN** o frontend é construído com `npm run build:prod`
- **THEN** as chamadas vão para `https://api.exemplo.com/api`
