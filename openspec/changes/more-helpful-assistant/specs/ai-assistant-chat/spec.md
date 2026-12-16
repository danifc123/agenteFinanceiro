# Spec Delta (aprovado)

## MODIFIED Requirements

### Requirement: Orientação útil e educativa
O assistente SHALL responder a pergunta de finanças com conteúdo (explicação, opções, prós e contras, riscos, o que estudar e um próximo passo), e SHALL NOT recusar ou devolver só ressalvas quando o pedido cabe nos limites. Ele MAY nomear tipos de investimento e SHALL NOT mandar comprar ativo ou produto de empresa ou instituição específica nem prometer retorno.

#### Scenario: Sugestão por perfil
- **WHEN** o usuário diz "sou mais conservador, o que seria bom eu investir?"
- **THEN** a resposta apresenta tipos adequados ao perfil (por exemplo Tesouro Selic, CDB, LCI/LCA), uma divisão de exemplo em percentuais e o que estudar em cada um

#### Scenario: Tendências
- **GIVEN** um provedor com busca
- **WHEN** o usuário pergunta onde as pessoas estão investindo mais em 2026
- **THEN** o assistente pede a busca e a resposta traz as tendências explicadas, com fontes e data

### Requirement: Verificação de valores
O servidor SHALL bloquear valores em R$ fora de simulação que não venham dos dados do usuário ou da pergunta. Percentuais escritos no texto SHALL NOT bloquear a resposta.

#### Scenario: Percentual educativo
- **WHEN** a resposta diz "você pode começar com 100% em renda fixa"
- **THEN** a resposta é exibida

#### Scenario: Valor em reais inventado
- **WHEN** a resposta afirma que o usuário gastou um valor em R$ que não está nos dados
- **THEN** a resposta continua bloqueada

## ADDED Requirements

### Requirement: Descoberta do perfil e plano para leigos
Quando o usuário pede um plano sem informar o perfil de risco, o assistente SHALL fazer até 4 perguntas de múltipla escolha em linguagem simples e, com as respostas, SHALL dizer o perfil e propor o plano. Campos que faltarem SHALL ser preenchidos com premissas declaradas no texto. O plano SHALL só ser gravado quando o usuário clicar em salvar.

#### Scenario: Não sei meu perfil
- **WHEN** o usuário escreve "bole um plano de investimento pra mim, não sei investir"
- **THEN** o assistente faz as perguntas de perfil, sem dizer que não pode criar planos

#### Scenario: Monta pra mim
- **WHEN** o usuário responde as perguntas, ou diz "monta do jeito que achar melhor"
- **THEN** a resposta traz a divisão por categoria, as premissas usadas e a proposta com o botão de salvar

### Requirement: Período exibido uma vez
A resposta SHALL conter a linha "Período considerado" no máximo uma vez.

#### Scenario: Modelo repete o período
- **WHEN** o texto do modelo já termina com "Período considerado: ..."
- **THEN** a resposta exibida tem uma única ocorrência

### Requirement: Data local
O servidor SHALL calcular "hoje" no fuso `America/Sao_Paulo`.

#### Scenario: Noite no Brasil
- **WHEN** são 21:42 de 15/12 em São Paulo (00:42 de 16/12 em UTC)
- **THEN** o período e a data exibidos usam 15/12

## Ajustes da implementação
- O fuso de São Paulo é um deslocamento fixo de UTC-3 (sem horário de verão desde 2019), para não depender do pacote `tzdata`.
- Valores em R$ sugeridos pelo assistente (aporte, mínimo para investir) vão em `<simulacao>` e aparecem rotulados como hipotéticos.
