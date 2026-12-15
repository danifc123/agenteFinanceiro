# Design

## D1. A IA propõe, o usuário confirma
O assistente continua somente leitura (requisito "O assistente não altera dados" do `ai-assistant-chat`). A proposta é só dado devolvido na resposta do chat. A criação do plano acontece no navegador, com o token do usuário, no endpoint existente. Assim, texto vindo de provedor ou de dados nunca grava nada por conta própria.

## D2. Como a proposta viaja
- O modelo escreve, no fim da resposta, no máximo um bloco `<plano>{JSON}</plano>` com os campos: `nome`, `objetivo` (`reserva_emergencia`, `medio_prazo` ou `aposentadoria`), `perfilRisco` (`conservador`, `moderado` ou `agressivo`), `prazoAnos`, `valorInicial`, `aporteMensal`, `taxaAnual`. Na resposta do chat, objetivo e perfil voltam como os números dos enums, o formato que o endpoint de planos já aceita.
- O servidor extrai o bloco **antes** da verificação de valores, valida e o remove do texto exibido. Os números do bloco são hipóteses para o usuário revisar, então não passam pela verificação de "valor igual ao dado do sistema"; o texto fora do bloco continua verificado como hoje.
- `RespostaChatResponse` ganha o campo opcional `propostaPlano` (`null` quando não há proposta ou quando ela é inválida). `verificada=false` nunca devolve proposta.
- O bloco é lido **só da resposta do modelo**. O texto do usuário e os dados passam por `neutralizar`, que troca `<` e `>`; logo, o usuário não consegue forjar um bloco `<plano>` nem pelos lançamentos.

## D3. Validação da proposta (falha fechada)
A proposta é descartada, sem derrubar a resposta de texto, se: houver mais de um bloco, JSON inválido, campo faltando ou desconhecido, enum desconhecido, prazo fora de 1 a 60 anos, taxa fora de 0 a 30 % a.a., valores negativos, valor inicial e aporte ambos zero, ou o bloco estiver dentro de `<simulacao>`. Descartada, o texto ganha um aviso curto de que não foi possível montar uma proposta válida.

## D4. A taxa anual é uma hipótese
O plano precisa de uma taxa para projetar. A persona deve pedir ao usuário uma premissa ou usar uma referência conservadora que ela diga ser hipotética. O cartão rotula: "Taxa anual hipotética, não é garantia de retorno".

## D5. Sem persistência da proposta
O histórico guarda só o texto (sem o bloco). Ao recarregar a página, o cartão some; o usuário pede de novo ou usa a tela de Investir. Evita estado novo no banco.

## Riscos
- O modelo pode errar números ou formato: por isso a validação, a revisão no cartão e a ação explícita de salvar.
- Parecer recomendação personalizada: a persona e o cartão reforçam que é uma proposta de organização com premissas do próprio usuário, não uma indicação de investimento.
