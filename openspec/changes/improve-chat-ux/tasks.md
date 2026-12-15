# Tasks

> Frontend: `cd frontend\finance-control; npx ng test --watch=false`. Escrever o teste primeiro e vê-lo falhar pelo motivo certo.

- [x] 1. Parser de markdown (`shared/markdown/markdown.ts`): blocos, inline, sublistas, tabelas, e casos de segurança (HTML, imagem, link `javascript:`, marcação incompleta).
- [x] 2. `MarkdownComponent` (`<app-markdown>`) sem `innerHTML`; usar nas mensagens do assistente.
- [x] 3. Indicador de carregamento, limpar a caixa ao enviar e devolver o texto em caso de erro, aviso após 8 s.
- [x] 4. Layout de aplicativo (cabeçalho, lista com rolagem própria, caixa fixa), caixa que cresce, Enter/Shift+Enter, contador perto do limite.
- [x] 5. Sugestões no estado vazio.
- [x] 6. Testes, build de produção e conferência visual (celular e desktop; claro e escuro).
