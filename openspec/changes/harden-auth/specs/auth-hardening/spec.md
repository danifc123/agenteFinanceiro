# Spec Delta

## Purpose

Reduz o risco de força bruta no login e de contas duplicadas ou com senha trivial no cadastro.

## ADDED Requirements

### Requirement: Limite de tentativas de login
O sistema SHALL aceitar no máximo 10 tentativas de login por minuto para o mesmo e-mail (normalizado), acertando a senha ou não. Passado o limite, SHALL responder 429 com `Retry-After`, sem verificar a senha. O limite SHALL valer também para e-mails sem conta.

#### Scenario: Passou do limite
- **GIVEN** 10 tentativas de login para o mesmo e-mail no último minuto
- **WHEN** chega a 11ª tentativa, inclusive com a senha correta
- **THEN** o sistema responde 429 com `Retry-After` e não autentica

#### Scenario: E-mail inexistente
- **GIVEN** 10 tentativas para um e-mail sem conta
- **WHEN** chega a 11ª
- **THEN** o sistema responde 429, igual a uma conta existente

#### Scenario: Outro e-mail não é afetado
- **GIVEN** o limite atingido para o e-mail A
- **WHEN** o e-mail B tenta entrar
- **THEN** a tentativa de B é processada normalmente

#### Scenario: Variação de maiúsculas
- **GIVEN** 10 tentativas para `ana@x.com`
- **WHEN** chega uma tentativa para `ANA@x.com`
- **THEN** o sistema responde 429

### Requirement: Senha forte no cadastro
O sistema SHALL recusar com 422 o cadastro cuja senha tenha menos de 8 caracteres, mais de 72 bytes, ou não tenha ao menos uma letra e um número. O login SHALL continuar aceitando qualquer senha já cadastrada.

#### Scenario: Senha curta
- **WHEN** alguém se cadastra com a senha `Ab1`
- **THEN** o sistema responde 422 e não cria a conta

#### Scenario: Senha sem número ou sem letra
- **WHEN** alguém se cadastra com `somenteletras` ou `12345678`
- **THEN** o sistema responde 422 e não cria a conta

#### Scenario: Senha longa demais
- **WHEN** alguém se cadastra com uma senha de mais de 72 bytes
- **THEN** o sistema responde 422 (o bcrypt ignoraria o excedente)

#### Scenario: Conta antiga com senha fraca
- **GIVEN** uma conta cadastrada antes desta regra com senha curta
- **WHEN** o dono faz login com ela
- **THEN** o login funciona

### Requirement: E-mail válido e normalizado
O sistema SHALL recusar com 422 o cadastro com e-mail fora do formato `usuario@dominio.tld`, e SHALL guardar o e-mail sem espaços nas pontas e em minúsculas. A busca por e-mail (login, duplicidade, recuperação de senha) SHALL ignorar diferença de maiúsculas.

#### Scenario: Formato inválido
- **WHEN** alguém se cadastra com o e-mail `ana`
- **THEN** o sistema responde 422

#### Scenario: Duplicidade por maiúsculas
- **GIVEN** a conta `ana@x.com`
- **WHEN** alguém se cadastra com `  Ana@X.com `
- **THEN** o sistema responde 400 informando que o e-mail já existe

#### Scenario: Login com outra caixa
- **GIVEN** a conta `ana@x.com`
- **WHEN** o dono entra com `ANA@x.com` e a senha correta
- **THEN** o login funciona

#### Scenario: Conta antiga com maiúsculas
- **GIVEN** uma conta gravada antes desta regra como `Ana@x.com`
- **WHEN** o dono entra com `ana@x.com`
- **THEN** o login funciona
