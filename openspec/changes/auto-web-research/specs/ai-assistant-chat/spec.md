# Spec Delta (aprovado; ajustes da implementação no fim)

## REMOVED Requirements

### Requirement: Chave de pesquisa na tela
A tela deixa de ter a chave "Pesquisar na internet" e o pedido deixa de aceitar `pesquisarNaInternet` (ver `improve-assistant-research`).

## MODIFIED Requirements

### Requirement: Pesquisa na internet sob demanda
Quando o provedor tem busca nativa e a IA indica que precisa de informação externa, o servidor SHALL pesquisar na internet automaticamente, sem ação do usuário, e SHALL devolver a resposta pesquisada com `fontes`, a data da pesquisa e o aviso de que a informação pode estar desatualizada. Sem esse pedido da IA, nenhuma busca SHALL ser feita.

#### Scenario: Pergunta que precisa de informação externa
- **WHEN** o usuário pergunta quais são os investimentos mais comuns para quem tem 20 anos e a IA pede a busca
- **THEN** a resposta traz o texto pesquisado, as fontes, a data e o aviso, e começa com "Pesquisei: «consulta»"

#### Scenario: Pergunta que a IA sabe responder
- **WHEN** a IA responde sem pedir busca
- **THEN** o provedor de pesquisa não é chamado e o fluxo é o de hoje

#### Scenario: Provedor sem busca
- **GIVEN** um provedor sem busca nativa
- **THEN** a persona não oferece a busca, e um pedido de busca que ainda assim apareça é removido do texto

## ADDED Requirements

### Requirement: Consulta de pesquisa segura
O servidor SHALL aceitar uma consulta somente se ela estiver num único bloco, em uma linha, com 5 a 200 caracteres, sem `<`, `>`, `{`, `}`, `[`, `]`, `R$` ou `%`, e sem conter texto de 3 ou mais caracteres nem número (exceto números pequenos e anos) que apareça nos dados do usuário (descrições, categorias, nomes de planos, e-mail, valores). A busca SHALL receber só a consulta, nunca os dados do usuário nem o histórico.

#### Scenario: Consulta geral
- **WHEN** a IA pede a busca "investimentos mais comuns entre jovens de 20 anos"
- **THEN** a busca é feita com esse texto

#### Scenario: Consulta com dado do usuário
- **GIVEN** uma despesa com a descrição "Clínica Dr. Souza"
- **WHEN** a IA pede a busca "clinica dr. souza preços"
- **THEN** nenhuma busca é feita e a resposta pede para reformular com termos gerais

#### Scenario: Consulta com valor
- **GIVEN** uma receita de 8.450,00
- **WHEN** a consulta contém "8450" ou "R$"
- **THEN** nenhuma busca é feita

#### Scenario: Conteúdo enviado
- **WHEN** uma busca é feita
- **THEN** o bloco de sistema da busca não contém `<dados_do_usuario>` e a única mensagem é a consulta

### Requirement: Transparência da consulta
A resposta pesquisada SHALL começar com "Pesquisei: «consulta»" e o campo `consultaPesquisada` da resposta SHALL trazer a consulta.

#### Scenario: Consulta visível
- **WHEN** uma pesquisa é feita
- **THEN** o texto começa com "Pesquisei: «…»" e `consultaPesquisada` tem a consulta

### Requirement: Limite diário sem erro
Ao exceder 20 pesquisas por dia, o servidor SHALL NOT pesquisar e SHALL responder 200 com uma mensagem do assistente explicando que o limite do dia acabou e que ele pode responder com o que já sabe se o usuário reformular.

#### Scenario: Limite excedido
- **WHEN** a IA pede a 21ª busca do dia
- **THEN** nenhuma busca é feita e a resposta é a mensagem de limite

### Requirement: Mensagem única por pergunta
Uma pergunta pesquisada SHALL contar uma vez no limite de perguntas por minuto e SHALL gravar no histórico apenas a pergunta original e a resposta pesquisada.

#### Scenario: Histórico
- **WHEN** uma pergunta é pesquisada
- **THEN** o histórico ganha duas mensagens: a pergunta e a resposta pesquisada

## Ajustes da implementação
- A conferência de dado privado compara palavras (4+ letras, sem acento e sem diferenciar maiúsculas) das descrições dos lançamentos e dos nomes de planos, e números com 3+ dígitos que não sejam ano. **Categorias não entram**: são rótulos genéricos e bloqueariam consultas legítimas como "investimentos". O e-mail nunca vai no contexto do provedor, então não há o que comparar.
- Consulta recusada ou limite diário estourado voltam como resposta normal (200) do assistente, gravada no histórico.
- O balão de espera continua "Pensando" (a IA só decide pesquisar depois da primeira chamada).
