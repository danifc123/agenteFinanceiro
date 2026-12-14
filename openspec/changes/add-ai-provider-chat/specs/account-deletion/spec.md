# Spec Delta

## Purpose

Permite que o usuário exclua a própria conta e todos os dados dele, atendendo ao direito do titular de apagar os seus dados pessoais.

## ADDED Requirements

### Requirement: Usuário exclui a própria conta
O sistema SHALL permitir que o usuário autenticado exclua a própria conta, desde que confirme com a senha atual. A exclusão SHALL apagar a conta e todos os dados dele: receitas, despesas, categorias criadas por ele, investimentos, planos de investimento, configuração de provedor de IA (incluindo a chave), histórico de conversas e meta de aposentadoria.

#### Scenario: Exclusão bem-sucedida
- **GIVEN** um usuário autenticado com receitas, despesas, configuração de IA e histórico de conversas
- **WHEN** ele solicita a exclusão da conta informando a senha correta
- **THEN** a conta e todos os dados dele deixam de existir no sistema

#### Scenario: Planos de investimento removidos
- **GIVEN** um usuário com planos de investimento salvos
- **WHEN** ele exclui a própria conta com a senha correta
- **THEN** nenhum plano de investimento dele permanece no sistema

#### Scenario: Senha incorreta
- **GIVEN** um usuário autenticado
- **WHEN** ele solicita a exclusão da conta informando a senha errada
- **THEN** o sistema recusa, não apaga nada e informa que a senha não confere

#### Scenario: Senha não informada
- **GIVEN** um usuário autenticado
- **WHEN** ele solicita a exclusão da conta sem informar a senha
- **THEN** o sistema recusa com erro de validação e não apaga nada

#### Scenario: Sessão após a exclusão
- **GIVEN** um usuário que excluiu a própria conta
- **WHEN** ele usa o token anterior para acessar qualquer rota
- **THEN** o sistema responde 401

#### Scenario: Dados de outros usuários preservados
- **GIVEN** os usuários A e B, ambos com dados
- **WHEN** A exclui a própria conta
- **THEN** todos os dados de B permanecem intactos

### Requirement: Exclusão sem autenticação
O sistema SHALL NOT excluir nenhuma conta a partir de uma requisição sem token válido, e SHALL NOT permitir que um usuário exclua a conta de outro.

#### Scenario: Sem token
- **WHEN** uma requisição sem token válido tenta excluir uma conta
- **THEN** o sistema responde 401 e nada é apagado

### Requirement: Conta Root
O sistema SHALL NOT permitir que o usuário Root exclua a própria conta, para que o sistema não fique sem administrador.

#### Scenario: Tentativa de exclusão do Root
- **GIVEN** o usuário Root autenticado
- **WHEN** ele solicita a exclusão da própria conta
- **THEN** o sistema recusa, informa o motivo e não apaga nada