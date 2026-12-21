# ADR 0006 — PDF como corpo cru, prévia sem estado e confirmação atômica

- **Status:** aceita para a `dev`; **ainda não validada com PDF de banco real nem com o Gemini real** (tarefa 10 aberta)
- **Evidência:** `openspec/changes/import-bank-statement-pdf/design.md` (D1, D2, D4, D7), `backend/app/routers/importacao.py`, `services/importacao.py`, `ia/extrato_pdf.py`, `ia/extrato_ia.py`

## Contexto
Importar extrato e fatura poupa digitação, mas o PDF é entrada não confiável, o Render gratuito tem
pouca memória e a IA pode inventar valores.

## Decisão
- **Dois passos sem estado:** `POST /importacao/extrato` devolve uma **prévia e não grava nada**; `POST /importacao/confirmar` revalida os itens (o cliente não é confiável) e grava **todos ou nenhum** numa transação. O PDF não é guardado.
- **PDF como corpo da requisição** (`application/pdf`), não multipart: o limite de 5 MB vale durante o envio (lido em blocos e interrompido), o Starlette não grava arquivo temporário e `python-multipart` fica desnecessário.
- Assinatura `%PDF-` conferida, até 20 páginas e 120.000 caracteres, extração fora do event loop, tudo em memória.
- Saída da IA em JSON compacto, lida com **falha fechada**; um item só entra se o **valor aparece no texto do PDF**; resposta cortada vira erro, nunca lista parcial.
- Repetidos (mesma natureza, data e valor, por contagem), pagamento de fatura, estorno e transferência vêm desmarcados com selo.

## Consequências
- PDF escaneado, com senha ou muito grande não funciona nesta versão (mensagens específicas).
- A conferência barra valor inventado, mas data, descrição e sinal ainda dependem da revisão do usuário.
- Dependência nova: `pypdf`.
