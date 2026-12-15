# Proposal (rascunho para aprovação)

## Why

A chave "Pesquisar na internet" obriga o usuário a decidir antes de perguntar se a IA vai precisar de informação de fora. Quem decide deveria ser a IA: "quais os 3 investimentos mais comuns para quem tem 20 anos" precisa de dados externos, e o usuário não deveria ter que saber disso.

Ligar a busca direto na conversa normal tem três problemas: a IA vê os dados financeiros do usuário e monta a consulta sozinha (vazamento para o Google, que no plano gratuito pode usar os dados), a verificação de valores bloqueia qualquer taxa que venha da internet, e o custo por consulta fica fora de controle.

## What Changes

1. **Busca automática com o servidor no controle.** O usuário pergunta normalmente. Se a IA precisar de informação externa, ela responde só com um pedido de busca (`<pesquisar>consulta</pesquisar>`) em vez de uma resposta. O servidor valida a consulta, faz a pesquisa **sem os dados do usuário** e devolve a resposta pesquisada, com aviso, data e fontes.
2. **Consulta segura.** Curta, em uma linha, sem `<`, `>`, `{`, `}`, sem R$ nem %, e sem nada que esteja nos dados do usuário (descrições, categorias, nomes de planos, valores, e-mail). Se for recusada, a busca não é feita e a resposta pede para reformular com termos gerais.
3. **Transparência.** A resposta começa com "Pesquisei: «consulta»".
4. **Sai a chave manual** "Pesquisar na internet" e o campo `pesquisarNaInternet` do pedido.
5. **Limite diário mantido** (20 pesquisas por usuário). Ao estourar, a resposta é uma mensagem normal explicando, não um erro.

**Não inclui**: misturar o resultado da internet com os dados do usuário numa mesma resposta (a resposta pesquisada é geral; para personalizar, o usuário pergunta de novo com base nos números dele); busca em provedores sem busca nativa; propor plano a partir de pesquisa.

## Limitações assumidas

- Uma pergunta que precisa dos dados e da internet ao mesmo tempo recebe uma resposta geral da pesquisa.
- Perguntas pesquisadas fazem duas chamadas ao provedor (a primeira só decide). Levam mais tempo; o balão de espera e o aviso de demora continuam valendo.
- A decisão de pesquisar depende do modelo seguir a instrução. Modelos pequenos podem pesquisar de menos ou demais.
