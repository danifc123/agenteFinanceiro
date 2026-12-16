# Proposal (aprovada em 15/12/2026)

## Why
Com a persona nova as respostas ficaram mais longas. Em uso real, uma resposta foi exibida cortada no meio (limite de 1024 tokens), sem aviso, e houve "provedor indisponível" com o prazo de 30 segundos.

## What Changes
1. Limite da resposta: 4096 tokens nos adaptadores (chat; a pesquisa do Google também).
2. Prazo do chat: 60 segundos.
3. Resposta que bate no limite é exibida com o aviso de que foi cortada e de que o usuário pode escrever "continue".
