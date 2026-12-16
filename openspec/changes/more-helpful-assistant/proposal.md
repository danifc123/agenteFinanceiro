# Proposal (aprovada em 15/12/2026)

## Why

O assistente barra mais do que ajuda. De uma conversa real do usuário e da leitura do código:

| O que apareceu | Causa no código |
|---|---|
| "não posso criar planos de investimento nesta versão" | `PERSONA` ainda tem "Você é somente leitura... informe que não pode", que contradiz a seção de plano |
| Leigo não consegue ter um plano | A persona exige objetivo, valores, prazo e perfil de risco antes de propor; quem não sabe investir não sabe o próprio perfil |
| "tendências de 2026" virou sermão | Os exemplos de quando pesquisar não cobrem tendências, e o texto empurra para não responder |
| Resposta inteira escondida por "100,00%" | `verificar_valores` bloqueia qualquer percentual que não esteja nos dados, inclusive os educativos ("100% em renda fixa") |
| "Período considerado" duplicado | A persona manda o modelo informar o período e o serviço também anexa |
| Data 16/12 numa conversa de 15/12 às 21:42 | `get_hoje` usa `date.today()` num servidor em UTC |

Observação: em 15/12/2026 a API publicada ainda não expunha `propostaPlano` nem os campos de pesquisa, ou seja, o Render não estava rodando a `main` atual. O deploy precisa ser resolvido à parte.

## What Changes

1. **Postura:** responder primeiro, com conteúdo completo e material para estudar; ressalvas curtas, no fim.
2. **Perfil de investidor na conversa:** se o usuário quer um plano e não conhece o perfil, o assistente faz até 4 perguntas simples de múltipla escolha, diz qual perfil saiu e por quê.
3. **Plano mesmo sem todos os dados:** com o perfil (ou "monta pra mim"), propõe o plano usando premissas declaradas (aporte a partir da sobra, prazo a partir da meta, taxa hipotética), com divisão por categoria, e o usuário ajusta antes de salvar. Sai a frase "somente leitura... não posso".
4. **Conteúdo de mercado:** tendências e "onde estão investindo" disparam a pesquisa. Pode citar e explicar tipos de investimento pelo nome (Tesouro Selic, Tesouro IPCA+, CDB, LCI/LCA, FII, ETF), com prós, contras, para quem serve e o que estudar.
5. **Verificação:** valores em R$ sobre o usuário continuam estritos. Percentuais soltos deixam de bloquear a resposta; percentuais dos dados do usuário continuam vindo por marcador.
6. **Correções:** período aparece uma vez; "hoje" passa a ser a data em `America/Sao_Paulo`.

## O que continua proibido

- Mandar comprar um ativo ou produto específico de uma empresa ou instituição (ação X, fundo Y, CDB do banco Z).
- Prometer ou garantir rentabilidade.
- Salvar plano sem o usuário clicar em salvar.
- Enviar dados do usuário na pesquisa.

## Risco assumido

Sem o bloqueio de percentuais, o modelo pode escrever um percentual errado sobre os dados do usuário sem ser pego. Valores em R$ continuam conferidos.
