# Proposal (rascunho para aprovação)

## Why

O assistente respondeu de forma rasa a pedidos como "onde investir", "dicas" e "passo a passo para quem é leigo", e não sabe nada do mercado de hoje (taxas, cenário). O objetivo do produto é um agente que **ensina**: apresenta os caminhos, explica o que pode acontecer em cada um e deixa a decisão com o usuário. O sistema não determina nada.

## What Changes

1. **Persona educativa e estruturada** (muda só o prompt): trilha para leigos (reserva, dívidas, renda fixa, diversificação, renda variável), termos explicados, cenários do que pode acontecer (bom e ruim), comparação em tabela, "próximo passo" ao fim. As respostas já são exibidas formatadas (ver `improve-chat-ux`).
2. **Pesquisa na internet sob demanda** ("Pesquisar na internet", desligada por padrão, escolhida a cada pergunta): o modelo consulta o Google pela ferramenta nativa do provedor e a resposta traz as **fontes** e a data da pesquisa.
3. **Privacidade**: no modo pesquisa os dados financeiros do usuário **não são enviados**; só a pergunta atual vai ao provedor e à busca.

**Não inclui**: indicar produto, fundo, ação ou instituição como "o melhor" nem dizer o que comprar; propor plano a partir de pesquisa; busca automática sem o usuário pedir; provedores sem busca nativa (Anthropic, OpenAI e genérico ficam para depois).

## Decisões que dependem de você

| # | Decisão | Recomendação |
|---|---|---|
| 1 | O que o assistente pode citar ao falar de "lugares para investir" | Categorias, locais públicos (Tesouro Direto, B3, corretoras reguladas pela CVM, bancos), critérios de comparação e taxas **com fonte e data**. Sem "invista no produto X". |
| 2 | Como a pesquisa é acionada | Chave "Pesquisar na internet" por pergunta, desligada por padrão. |
| 3 | Como pesquisar | Ferramenta nativa do Google/Gemini (sem chave extra). Alternativa: API de busca própria com chamada de funções, mais código e uma segunda chave. |
| 4 | Dados pessoais na pesquisa | Nunca enviados (modo sem histórico e sem dados financeiros). |

## Custos e limites (conferidos na documentação do Gemini)

- Modelos Gemini 3 ou mais novos: a busca é cobrada **por consulta** que o modelo decide fazer; há 5.000 grátis por mês, compartilhadas entre os modelos, e depois US$ 14 por 1.000. A chave é a sua.
- Plano gratuito do Gemini: o Google pode usar os dados para melhorar os produtos dele. É um motivo a mais para não enviar dados pessoais.
- Os termos do uso da busca exigem exibir as sugestões de busca devolvidas (`searchEntryPoint`). Conferir o texto dos termos na implementação.
- A qualidade da resposta depende do modelo: `flash-lite` é o menor da família; um modelo maior responde melhor a perguntas de planejamento.
