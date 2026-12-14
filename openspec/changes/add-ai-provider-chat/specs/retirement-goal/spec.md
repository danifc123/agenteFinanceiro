# Spec Delta

## Purpose

Permite que o usuário cadastre a sua meta de aposentadoria (data de nascimento, idade desejada e renda mensal desejada), para que o assistente de IA use essa meta ao orientá-lo.

## ADDED Requirements

### Requirement: Usuário cadastra a meta de aposentadoria
O sistema SHALL permitir que o usuário autenticado cadastre uma meta de aposentadoria com três campos obrigatórios: data de nascimento, idade desejada para se aposentar (anos inteiros) e renda mensal desejada na aposentadoria (valor em reais com duas casas decimais). A idade atual SHALL ser calculada pelo sistema a partir da data de nascimento. Cada usuário SHALL ter no máximo uma meta.

#### Scenario: Cadastro bem-sucedido
- **GIVEN** um usuário autenticado sem meta
- **WHEN** ele envia data de nascimento que resulta em 35 anos, idade desejada de 55 e renda mensal desejada de R$ 8.000,00
- **THEN** o sistema guarda a meta para esse usuário

#### Scenario: Idade desejada menor ou igual à atual
- **WHEN** o usuário envia idade desejada menor ou igual à idade atual calculada
- **THEN** o sistema recusa com erro de validação que informa a regra

#### Scenario: Idade desejada acima do máximo
- **WHEN** o usuário envia idade desejada de 101 anos
- **THEN** o sistema recusa com erro de validação que informa o máximo de 100

#### Scenario: Idade atual fora da faixa
- **WHEN** o usuário envia data de nascimento que resulta em 17 anos ou em 81 anos
- **THEN** o sistema recusa com erro de validação que informa a faixa de 18 a 80 anos

#### Scenario: Data de nascimento no futuro
- **WHEN** o usuário envia data de nascimento posterior à data de hoje
- **THEN** o sistema recusa com erro de validação

#### Scenario: Renda desejada inválida
- **WHEN** o usuário envia renda mensal desejada igual a zero ou negativa
- **THEN** o sistema recusa com erro de validação

#### Scenario: Segunda meta
- **GIVEN** um usuário que já tem meta
- **WHEN** ele tenta cadastrar outra em vez de atualizar a existente
- **THEN** o sistema recusa e informa que só existe uma meta por usuário

### Requirement: Usuário consulta, atualiza e apaga a meta
O sistema SHALL permitir que o usuário consulte, atualize e apague a própria meta.

#### Scenario: Atualização
- **GIVEN** um usuário com meta
- **WHEN** ele atualiza a renda mensal desejada
- **THEN** a consulta seguinte mostra o novo valor

#### Scenario: Apagar
- **GIVEN** um usuário com meta
- **WHEN** ele apaga a meta
- **THEN** a consulta seguinte informa que não há meta

### Requirement: Isolamento da meta entre usuários
O sistema SHALL garantir que cada usuário acesse somente a própria meta. Tentar ler, alterar ou apagar a meta de outro usuário SHALL se comportar como se ela não existisse.

#### Scenario: Acesso à meta de outro usuário
- **GIVEN** os usuários A e B, ambos com meta
- **WHEN** A tenta consultar ou alterar a meta de B
- **THEN** o sistema responde 404 e nada de B é alterado nem revelado
