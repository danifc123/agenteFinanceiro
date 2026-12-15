# Spec Delta (rascunho)

## MODIFIED Requirements

### Requirement: Persona do assistente
A persona SHALL orientar o assistente a ensinar quem é leigo: perguntar o nível e o objetivo, explicar termos, seguir uma trilha (reserva de emergência, dívidas, renda fixa, diversificação, renda variável), apresentar o que pode acontecer em cenários bom e ruim, comparar opções em tabela quando ajudar, estruturar a resposta em markdown e terminar com um próximo passo. Ao falar de onde investir, SHALL citar categorias, locais públicos e critérios de comparação, e SHALL NOT indicar produto, fundo, ação ou instituição como a melhor escolha nem dizer o que o usuário deve comprar. SHALL deixar claro que a decisão e o estudo são do usuário e SHALL NOT prometer retorno.

#### Scenario: Pedido de passo a passo
- **WHEN** o usuário diz que é leigo e quer começar a investir
- **THEN** a resposta traz uma trilha em etapas, explica os termos e termina com o próximo passo

#### Scenario: Pedido do melhor investimento
- **WHEN** o usuário pergunta qual é o melhor investimento
- **THEN** o assistente explica as categorias e os critérios (prazo, risco, liquidez) e não indica um produto específico

## ADDED Requirements

### Requirement: Pesquisa na internet sob demanda
O pedido do chat SHALL aceitar `pesquisarNaInternet` (padrão falso). Com o valor verdadeiro e um provedor com busca nativa, o servidor SHALL consultar a internet pela ferramenta do provedor e devolver `fontes` (título e endereço http/https) e a data da pesquisa no texto. Sem o valor, nenhuma busca SHALL ser feita.

#### Scenario: Pesquisa ligada
- **WHEN** o usuário envia uma pergunta com a pesquisa ligada
- **THEN** a resposta traz as fontes, e o texto, que fica no histórico, traz a data e o aviso de pesquisa

#### Scenario: Pesquisa desligada
- **WHEN** o usuário envia uma pergunta sem ligar a pesquisa
- **THEN** o provedor é chamado sem a ferramenta de busca

#### Scenario: Provedor sem busca
- **GIVEN** um provedor que não oferece busca nativa
- **WHEN** o usuário liga a pesquisa
- **THEN** o servidor responde com um erro claro e nada é enviado ao provedor

### Requirement: Dados do usuário não vão na pesquisa
No modo pesquisa o servidor SHALL NOT enviar dados financeiros, meta, planos nem histórico ao provedor; SHALL enviar apenas a persona de pesquisa e a pergunta atual.

#### Scenario: Conteúdo enviado
- **WHEN** uma pesquisa é feita
- **THEN** o bloco de sistema não contém `<dados_do_usuario>` e a lista de mensagens tem só a pergunta atual

### Requirement: Resposta de pesquisa identificada e sem links do modelo
A resposta de pesquisa SHALL levar o aviso "Informações da internet, podem estar desatualizadas ou incorretas; confira na fonte", a data e a lista de fontes. Links escritos pelo modelo SHALL ser removidos do texto no servidor (fica o texto do link), e somente as fontes devolvidas pelo provedor SHALL ser links. Sem fontes devolvidas, a resposta SHALL avisar que não foi possível confirmar.

#### Scenario: Link no texto
- **WHEN** o modelo escreve `[clique](https://exemplo.com)` na resposta de pesquisa
- **THEN** a resposta traz "clique" sem link nem endereço

#### Scenario: Sem fontes
- **WHEN** o provedor não devolve fontes
- **THEN** a resposta mostra o aviso de que não foi possível confirmar

### Requirement: Pesquisa não altera dados nem propõe plano
No modo pesquisa um bloco de plano na resposta SHALL ser descartado, e nada SHALL ser criado ou alterado.

#### Scenario: Bloco de plano
- **WHEN** a resposta de pesquisa contém um bloco de plano
- **THEN** `propostaPlano` é nulo e o bloco não aparece no texto

### Requirement: Limite diário de pesquisas
O servidor SHALL limitar as pesquisas por usuário por dia (padrão 20) e responder 429 com mensagem clara ao exceder.

#### Scenario: Limite excedido
- **WHEN** o usuário faz a 21ª pesquisa do dia
- **THEN** a resposta é 429 e nenhuma busca é feita

### Requirement: Chave de pesquisa na tela
A tela SHALL mostrar a chave "Pesquisar na internet", desligada por padrão e a cada envio, com a explicação de que só a pergunta é enviada e os dados financeiros não.

#### Scenario: Ligar e enviar
- **WHEN** o usuário liga a chave e envia
- **THEN** o pedido leva `pesquisarNaInternet: true` e a chave volta a ficar desligada
