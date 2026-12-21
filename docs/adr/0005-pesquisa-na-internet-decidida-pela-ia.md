# ADR 0005 — Pesquisa na internet decidida pela IA, controlada pelo servidor

- **Status:** aceita (reconstruída; a mudança `auto-web-research` ainda se intitula "rascunho para aprovação", mas o código está publicado)
- **Evidência:** `backend/app/ia/consulta.py`, `ia/pesquisa.py`, `ia/adaptadores/google.py`, `services/assistente.py::_atender_pedido`, `openspec/changes/auto-web-research/proposal.md`

## Contexto
Uma chave "pesquisar na internet" obrigava o usuário a adivinhar se a IA precisaria de dados de
fora. Ligar a busca direto na conversa faria o modelo ver os dados financeiros e montar a consulta
sozinho (vazamento para o buscador), e a verificação de valores bloquearia toda taxa vinda da internet.

## Decisão
Quando precisa de informação externa, a IA responde **só** com `<pesquisar>consulta</pesquisar>`. O
servidor valida o formato (5–200 caracteres, uma linha, sem `< > { } [ ] %` nem `R$`), **recusa a
consulta se ela repetir palavra ou número dos dados do usuário**, confere o limite de 20 pesquisas por
dia e faz uma **segunda chamada contendo apenas a consulta** (sem dados, sem histórico, outra persona).
Links escritos pelo modelo são removidos; a resposta recebe data, fontes e um aviso.

## Consequências
- Só o adaptador do Google implementa `pesquisar` (ferramenta `google_search`); com os outros provedores o marcador é apenas removido.
- A resposta pesquisada não é verificada em reais; o aviso diz isso ao usuário.
- A validação falha fechada: na dúvida, a busca não acontece.
