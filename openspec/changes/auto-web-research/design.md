# Design (rascunho)

## D1. Pedido de busca pelo modelo
A persona ganha uma seção "PESQUISA NA INTERNET", incluída **só quando o provedor tem busca nativa** (`isinstance(provedor, ProvedorComPesquisa)`): "se precisar de informação atual ou externa que você não tem (taxas de hoje, estatísticas, produtos disponíveis), responda SOMENTE com `<pesquisar>consulta</pesquisar>`; consulta genérica de até 200 caracteres, sem valores, nomes ou dados do usuário; não pesquise o que já está nos dados dele nem conceitos que você sabe explicar". Provedores sem busca não recebem a seção; se emitirem o marcador mesmo assim, ele é removido do texto.

## D2. Extração e validação (`app/ia/consulta.py`, no molde de `proposta.py`)
Um único bloco, em uma linha, de 5 a 200 caracteres, sem `<`, `>`, `{`, `}`, `[`, `]`, sem `R$` nem `%`. Recusada também se contiver (sem diferenciar maiúsculas) qualquer texto com 3 ou mais caracteres vindo dos dados do usuário (descrições, categorias, nomes de planos, e-mail) ou qualquer número que apareça nos dados (valores), exceto números pequenos e anos (idade e ano são úteis na consulta). Se houver o marcador e outro texto, o outro texto é descartado (evita misturar afirmações sobre os dados do usuário com o pedido). Bloco de plano na mesma resposta é descartado.

## D3. Fluxo no serviço
1. Chamada normal, com dados e histórico (como hoje).
2. Sem marcador: segue o fluxo atual (verificação de valores, proposta de plano).
3. Com marcador válido: registra a pesquisa no limite diário (se estourou, devolve a mensagem de limite como resposta normal), chama `provedor.pesquisar` com a persona de pesquisa e **só a consulta**, aplica `remover_links`, monta o rodapé (aviso, data, fontes) e grava no histórico a pergunta original e a resposta pesquisada.
4. Com marcador inválido: não pesquisa; a resposta explica que não foi possível pesquisar e pede termos gerais.
O limitador do chat (10 por minuto) conta uma vez por pergunta do usuário, não por chamada ao provedor.

## D4. Contrato
- Pedido: remove `pesquisarNaInternet` (campo extra enviado por clientes antigos é ignorado).
- Resposta: mantém `pesquisaNaInternet`, `fontes`, `sugestoesBusca`; `periodo` fica nulo quando a resposta é pesquisada. Novo campo `consultaPesquisada` (texto) para a tela.

## D5. Tela
Remove a chave e o texto de ajuda. O balão de espera volta a ser só "Pensando". A resposta pesquisada mostra "Pesquisei: «consulta»" no começo, e as fontes e o quadro de sugestões do Google continuam como hoje.

## Riscos
- Injeção por dados: uma descrição de lançamento malformada pode tentar induzir uma consulta. A validação impede dados privados na consulta; o pior caso é uma consulta indesejada, visível ao usuário.
- Falso negativo da validação (dado privado que escapa): mitigado por comparar com tudo o que está no contexto; testes cobrem descrição, categoria, plano, e-mail e valores.
- Custo: cada pesquisa conta no teto diário.
