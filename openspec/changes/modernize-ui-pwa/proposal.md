# Proposal

## Why

O visual atual parece um sistema corporativo (barra de ícones no topo, cartões iguais, tipografia fria) e foi pensado para desktop. O produto é de uso pessoal e diário, em geral no celular, e o usuário quer instalá-lo no iPhone como um aplicativo.

## What Changes

- Novo sistema visual (cores, tipografia, raios, sombras, movimento) em claro e escuro, com os mesmos nomes de variável `--fc-*` para que todas as telas herdem a mudança.
- Layout mobile-first no estilo de app: barra de abas flutuante embaixo (Início, Despesas, Receitas, Investir, Mais) e uma tela "Mais" com assistente, IA, planos, conta, tema e sair. No desktop, barra lateral.
- Início, login e cadastro redesenhados; demais telas herdam o novo visual.
- O app passa a ser instalável (PWA): manifest, ícones, meta tags do iOS (tela cheia, barra de status, áreas seguras) e service worker.
- Valores em reais no formato brasileiro (`R$ 4.203,20`).
- O endereço da API passa a seguir o host da página, para abrir pelo IP do computador no celular da mesma rede.

**Não inclui**: app nativo na App Store, notificações push, publicação (hospedagem com HTTPS), modo offline com escrita, mudanças no backend além do que o teste no celular exigir.
