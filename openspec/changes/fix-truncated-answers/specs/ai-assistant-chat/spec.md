# Spec Delta

## ADDED Requirements

### Requirement: Resposta cortada é avisada
Quando o provedor interrompe a resposta por limite de tokens, o servidor SHALL exibir o texto recebido, SHALL remover bloco ou marcador que ficou sem fechar e SHALL acrescentar o aviso de que a resposta foi cortada e pode ser continuada.

#### Scenario: Plano cortado no meio
- **WHEN** o texto termina dentro de um bloco `<plano>` sem fechamento
- **THEN** o bloco não aparece, nenhuma proposta é devolvida e a resposta traz o aviso de corte

#### Scenario: Resposta completa
- **WHEN** o provedor termina a resposta normalmente
- **THEN** nenhum aviso de corte é exibido

## MODIFIED Requirements

### Requirement: Prazo da resposta
O servidor SHALL esperar até 60 segundos pela resposta do provedor no chat antes de responder que o provedor está indisponível.

#### Scenario: Resposta longa
- **WHEN** o provedor leva 45 segundos para responder
- **THEN** a resposta é exibida
