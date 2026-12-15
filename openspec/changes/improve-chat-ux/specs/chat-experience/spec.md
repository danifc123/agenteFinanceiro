# Spec Delta

## Purpose

O chat com o assistente fica legível, mostra claramente quando está processando e se comporta como a tela de um aplicativo de conversa.

## ADDED Requirements

### Requirement: Respostas do assistente formatadas
A tela SHALL exibir as respostas do assistente formatadas a partir de markdown: parágrafos, títulos, negrito, itálico, código em linha e em bloco, listas ordenadas e não ordenadas (com sublistas), citações, tabelas e links. O texto das mensagens do usuário SHALL ser exibido como texto simples.

#### Scenario: Lista e negrito
- **GIVEN** uma resposta com "**Reserva de emergência**" e uma lista com marcadores
- **WHEN** a resposta é exibida
- **THEN** o termo aparece em negrito e os itens aparecem como lista, sem os caracteres `**` e `-`

#### Scenario: Tabela
- **GIVEN** uma resposta com tabela em markdown
- **WHEN** ela é exibida
- **THEN** a tela mostra uma tabela com cabeçalho e linhas

#### Scenario: Mensagem do usuário
- **WHEN** o usuário envia "use **negrito**"
- **THEN** a mensagem dele aparece exatamente como digitada

### Requirement: Renderização segura
O sistema SHALL NOT interpretar HTML vindo da resposta. HTML bruto SHALL ser exibido como texto, imagens em markdown SHALL NOT ser carregadas (só o texto alternativo aparece) e apenas links `http` e `https` SHALL ser clicáveis, abrindo em nova aba com `rel="noopener noreferrer nofollow"`.

#### Scenario: HTML bruto
- **WHEN** a resposta contém `<script>alert(1)</script>` ou `<img src=x onerror=...>`
- **THEN** o texto aparece literalmente e nenhum elemento script ou img é criado

#### Scenario: Imagem em markdown
- **WHEN** a resposta contém `![x](https://exemplo.com/p.png?d=dados)`
- **THEN** nenhuma requisição é feita a esse endereço e o texto "x" é exibido

#### Scenario: Link perigoso
- **WHEN** a resposta contém `[clique](javascript:alert(1))`
- **THEN** o texto aparece sem link

#### Scenario: Marcação incompleta
- **WHEN** a resposta contém `**negrito sem fechar` ou uma tabela quebrada
- **THEN** a tela exibe o texto sem erro e sem perder conteúdo

### Requirement: Indicação de carregamento
Ao enviar uma pergunta, a tela SHALL limpar a caixa imediatamente, mostrar a pergunta e mostrar um balão do assistente com indicador animado, anunciado a leitores de tela (`role="status"`). Depois de 8 segundos sem resposta, o balão SHALL acrescentar um aviso de que pode levar alguns segundos. Se o envio falhar, a tela SHALL devolver o texto à caixa e mostrar o erro. A animação SHALL respeitar `prefers-reduced-motion`.

#### Scenario: Envio em andamento
- **WHEN** o usuário envia uma pergunta
- **THEN** a caixa fica vazia, a pergunta aparece na conversa e o balão animado do assistente é exibido até a resposta chegar

#### Scenario: Resposta demorada
- **GIVEN** um envio sem resposta há 8 segundos
- **THEN** o balão mostra "Isso pode levar alguns segundos"

#### Scenario: Falha no envio
- **WHEN** o servidor responde com erro
- **THEN** o balão some, o texto da pergunta volta à caixa e o erro é exibido

### Requirement: Layout de aplicativo de conversa
A tela do chat SHALL ocupar a altura disponível, com cabeçalho e caixa de pergunta sempre visíveis, e SHALL rolar somente a lista de mensagens. A lista SHALL rolar para o fim quando chegar uma mensagem. O aviso de que a IA pode errar SHALL permanecer visível, em formato compacto.

#### Scenario: Conversa longa
- **GIVEN** uma conversa com muitas mensagens
- **WHEN** a tela é exibida
- **THEN** a página não rola; só a lista de mensagens rola, e a caixa de pergunta continua visível

#### Scenario: Nova mensagem
- **WHEN** chega uma resposta
- **THEN** a lista rola até a última mensagem

### Requirement: Sugestões para começar
Quando não há mensagens, a tela SHALL mostrar sugestões de perguntas clicáveis; clicar em uma SHALL enviá-la como pergunta.

#### Scenario: Estado vazio
- **GIVEN** um usuário sem conversas e com provedor cadastrado
- **WHEN** ele clica em uma sugestão
- **THEN** a pergunta é enviada como se tivesse sido digitada

#### Scenario: Sem provedor
- **GIVEN** um usuário sem provedor cadastrado
- **THEN** as sugestões não aparecem e a tela orienta a cadastrar o provedor

### Requirement: Caixa de pergunta
A caixa SHALL crescer com o texto até 5 linhas, enviar com Enter, quebrar linha com Shift+Enter, e mostrar o contador de caracteres somente a partir de 90% do limite.

#### Scenario: Enter envia
- **WHEN** o usuário digita e pressiona Enter
- **THEN** a pergunta é enviada

#### Scenario: Shift+Enter
- **WHEN** o usuário pressiona Shift+Enter
- **THEN** a caixa recebe uma quebra de linha e nada é enviado
