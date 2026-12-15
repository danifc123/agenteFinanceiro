# Proposal

## Why

A tela do chat tem quatro problemas de uso:
1. A resposta da IA vem em markdown (`**negrito**`, listas, títulos) e aparece como texto cru, difícil de ler.
2. Ao enviar, o texto digitado continua na caixa e o aviso "Pensando..." é estático: parece que travou.
3. A conversa cresce e empurra a página inteira; a caixa de perguntas some lá embaixo.
4. A tela não tem pontos de partida para quem é leigo e não sabe o que perguntar.

## What Changes

- **Markdown seguro**: respostas do assistente são exibidas formatadas (títulos, negrito, itálico, listas e sublistas, tabelas, citações, código, links http/https). A renderização é feita por componentes do Angular a partir de um parser próprio, sem `innerHTML`: HTML bruto vira texto, imagens não são carregadas e só links http/https são clicáveis. Mensagens do usuário continuam em texto simples.
- **Carregamento visível**: ao enviar, a caixa é limpa na hora (e o texto volta se o envio falhar), a pergunta aparece e surge um balão do assistente com pontos animados, anunciado a leitores de tela. Após 8 segundos, o balão acrescenta "Isso pode levar alguns segundos". Respeita `prefers-reduced-motion`.
- **Layout de aplicativo**: o chat ocupa a altura da tela; só a lista de mensagens rola, com o cabeçalho (título e "Apagar histórico") e a caixa de pergunta sempre visíveis. A rolagem vai ao fim a cada mensagem. O aviso legal fica compacto, sempre visível.
- **Pontos de partida**: no estado vazio, sugestões clicáveis (por exemplo, "Como começo a investir sendo leigo?") enviam a pergunta.
- **Caixa de pergunta**: cresce com o texto (até 5 linhas), Enter envia e Shift+Enter quebra linha, botão de enviar com ícone, contador só perto do limite.

**Não inclui**: resposta em streaming (a API devolve a resposta inteira), pesquisa na web e mudança da persona (outra mudança), edição de mensagens.
