# Design system dos diagramas

Tudo aqui é **gerado por código** (`generator/`), a partir das conclusões de
[`../processo-do-sistema.md`](../processo-do-sistema.md). As ilustrações são **conceituais**: não são capturas de tela.

## Paleta

Tirada das variáveis `--fc-*` de `frontend/finance-control/src/styles.css`, para que a documentação pareça o app.

| Papel | Escuro | Claro | Uso nos diagramas |
|---|---|---|---|
| Fundo | `#0B1020` | `#F2F4F8` | tela |
| Cartão | `#151B2D` | `#FFFFFF` | nós e notas |
| Texto | `#F3F5FA` | `#131A2A` | títulos |
| Teal (primário) | `#36D6A4` | `#0A8763` | pedido do usuário, sucesso |
| Azul (moradia) | `#6CC2E8` | `#1F6F94` | banco de dados |
| Âmbar (poupança) | `#FFC857` | `#946200` | regra, limite, atenção |
| Rosa (despesa) | `#FF8076` | `#C43A2F` | bloqueio, erro, dado sensível |
| Violeta (info) | `#A79EFF` | `#5A4FD3` | IA e provedor |

## Convenções

| Elemento | Significado |
|---|---|
| Seta contínua | Chamada (ida) |
| Seta tracejada | Resposta (volta) |
| Cartão arredondado com ícone | Participante ou regra aplicada no servidor |
| Número no círculo | Ordem do passo; o mesmo número aparece na legenda inferior |
| Ponto que corre pela seta | O dado em trânsito |
| Passos já feitos escurecem | O olho acompanha só o passo atual |

Ícones: grade 24×24, traço 1,75, pontas arredondadas, sem preenchimento ([`icones-dark.svg`](icones-dark.svg), um arquivo por ícone em [`icons/`](icons/)).
Fontes: apenas as do sistema (nenhuma fonte baixada).

## Arquivos

| Tipo | Arquivos |
|---|---|
| Estrutura (SVG, escuro e claro) | `topologia`, `camadas`, `modulos`, `modelo-de-dados`, `seguranca`, `desenvolvimento`, `icones` |
| Sequências animadas (SVG) | `sequencia-requisicao`, `sequencia-autenticacao`, `sequencia-chat-verificacao`, `sequencia-chat-pesquisa`, `sequencia-importacao` |
| GIFs | `gifs/hero`, `requisicao-autenticada`, `autenticacao`, `chat-verificacao`, `chat-pesquisa`, `importacao-pdf` (tema escuro, 760 px de largura, 10 quadros/s, 64 cores, repetição infinita) |

## Como a animação funciona

- **SVG:** animação CSS (`@keyframes`) dentro do próprio arquivo, sem script. Cada passo aparece em sequência, a seta se desenha, um ponto percorre o trajeto, a legenda troca e, no fim do ciclo, tudo recomeça. Com `prefers-reduced-motion`, todos os passos aparecem de uma vez.
- **GIF:** a mesma especificação de passos é renderizada com fundo plano, fontes maiores e largura de 760 px (legível no celular), quadro a quadro no Edge/Chromium, e montada com Pillow (quadros idênticos são fundidos para reduzir o tamanho).
- Cada SVG tem `<title>` e `<desc>`; nenhum tem script, `@import` ou imagem remota (`generator/validate_svgs.py` confere).

## O que foi e não foi refeito

- Todos os SVGs e GIFs foram regenerados e **olhados** (quadros do início, meio e fim) na criação desta documentação.
- Verificação visual em tema claro e em ~390 px de largura foi feita por amostragem, não em todos os 76 arquivos.
- Nada foi comparado com capturas reais do app: as telas não aparecem nos desenhos.
