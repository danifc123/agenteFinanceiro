# ADR 0003 — Verificação de valores em reais com falha fechada

- **Status:** aceita (reconstruída; decisões D3 de `add-ai-provider-chat` e correções em `more-helpful-assistant`)
- **Evidência:** `backend/app/ia/verificacao.py`, `services/assistente.py`, `tests/unit/test_ia_verificacao.py`

## Contexto
Um modelo de linguagem pode errar ou inventar números. Num app financeiro, um valor errado dito com
segurança é pior do que nenhuma resposta.

## Decisão
O modelo cita números por **chave** (`{{despesas_2026_03}}`) e o **servidor** troca pela quantia que ele
mesmo calculou. Todo valor em R$ escrito solto precisa ser igual a um valor calculado pelo servidor ou
citado na própria pergunta; senão a resposta é **bloqueada** e o usuário vê só os valores certos
(`mensagem_de_divergencia`), nunca o texto do modelo. Marcação malformada também bloqueia. Valores
dentro de `<simulacao>` não são verificados e saem rotulados como hipotéticos. Percentuais soltos
**não** bloqueiam (bloqueá-los escondia respostas educativas inteiras).

## Consequências
- O selo `verificada` na resposta diz ao frontend se houve substituição.
- A resposta de pesquisa na internet **não** passa por essa verificação (os números vêm de fora); ela leva aviso, data e fontes.
- Respostas legítimas podem ser bloqueadas por formatação; a persona foi ajustada para citar por chave.
