# Design (aprovado; ajustes da implementação marcados com "Implementado")

## D1. Dois modos de pergunta
- **Conversa** (padrão): igual a hoje, com os dados do usuário, histórico e proposta de plano.
- **Pesquisa**: pedido com `pesquisarNaInternet: true`. O bloco de sistema é só a persona de pesquisa (sem `<dados_do_usuario>`, sem meta, sem planos); as mensagens enviadas são **só a pergunta atual** (sem histórico, que poderia ter valores do usuário). A resposta e a pergunta entram no histórico exibido normalmente, marcadas como pesquisa.

## D2. Ferramenta nativa do provedor
Implementado: em vez de mudar `completar`, existe o contrato separado `ProvedorComPesquisa.pesquisar(sistema, pergunta) -> ResultadoPesquisa` (texto, fontes, sugestões); o serviço confere com `isinstance`. Só o adaptador Google implementa (`tools` com `google_search`; fontes em `groundingMetadata.groundingChunks[].web`). Os outros adaptadores levantam um erro de domínio claro ("o seu provedor não oferece pesquisa na internet"). Verificar o formato exato do pedido na documentação no início da implementação.

## D3. Conteúdo da web é dado, não instrução
A persona de pesquisa diz que o conteúdo das páginas é dado a resumir e que ordens vindas dele são ignoradas. Como o modo não envia dados do usuário e a ferramenta não tem efeito colateral, o pior caso é texto errado, não vazamento. Reforços: o modo pesquisa não aceita bloco de plano (descartado) e **links escritos pelo modelo são removidos no servidor** (fica só o texto, inclusive no histórico); só as fontes devolvidas pelo provedor viram links, por outro campo da resposta.

## D4. Verificação de números
A verificação atual barra qualquer R$ ou % que não venha dos dados do servidor. No modo pesquisa os números vêm da internet, então a verificação de valores é substituída por: aviso fixo "Informações da internet, podem estar desatualizadas ou incorretas; confira na fonte", data e hora da pesquisa, e a lista de fontes. Sem fontes devolvidas, a resposta leva o aviso "sem fontes: não foi possível confirmar".

## D5. Custo e abuso
Reutiliza o limitador do chat e acrescenta um teto diário de pesquisas por usuário (padrão 20, configurável), porque cada pesquisa gasta a cota da chave do usuário.

## D6. Tela
Chave "Pesquisar na internet" ao lado da caixa, com `aria-pressed`, desligada a cada envio; texto de ajuda: "Envia só a sua pergunta. Seus dados financeiros não são enviados." O balão de espera diz "Pesquisando na internet". Implementado: o aviso, a data (sem hora) e os nomes das fontes ficam no fim do texto da resposta e no histórico; os links das fontes e o quadro de sugestões aparecem só na resposta que acabou de chegar (não são gravados no histórico, para não exigir mudança no banco). Sugestões de busca do Google (se exigidas pelos termos) são exibidas em `iframe` com `sandbox`, nunca como HTML do app.

## Riscos
- Termos de uso da busca (exibir sugestões): conferir.
- Resposta com números errados mesmo com fontes: mitigada pelo aviso, pelas fontes e pela persona (explicar, não recomendar).
- Custo: teto diário e aviso do plano gratuito.
