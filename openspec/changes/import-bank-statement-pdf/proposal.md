# Proposal

## Why

Hoje cada receita e despesa é digitada à mão. A tela "Conectar banco" é só um aviso de Open Finance e não importa nada. Sem lançamentos, o dashboard fica vazio e o assistente tem pouco a dizer sobre as finanças do usuário.

## What Changes

Uma tela **Importar extrato**:

1. O usuário diz se o PDF é **extrato da conta** ou **fatura do cartão**, escolhe o arquivo e autoriza o envio das movimentações ao provedor de IA dele.
2. O servidor extrai o texto, remove dados de identificação e pede à IA as movimentações organizadas.
3. A tela mostra uma lista editável com os campos do formulário de lançamento: tipo (fixa ou variável), valor, data, descrição e categoria (entre as do usuário), além de receita ou despesa. Possíveis repetidos, pagamento de fatura e estornos vêm desmarcados.
4. O usuário revisa e clica em **Importar**. Só então os lançamentos são gravados, todos de uma vez ou nenhum, como receitas e despesas normais.

Junto entra uma **máscara no campo de valor** (receita, despesa e tela de revisão), que hoje aceita letras.

## O que o usuário precisa aceitar

- **As movimentações vão para o provedor de IA** (hoje o Google). CPF, CNPJ, agência, conta, cartão e o nome do titular são removidos antes, mas as descrições seguem (nomes de lojas e, em Pix, possivelmente nomes de pessoas). No plano gratuito do Gemini, o Google pode usar o que recebe.
- **PDF escaneado (foto) ou com senha não funciona** nesta versão.
- **Extrato muito grande precisa ser dividido** (por exemplo, 15 dias por vez). Uma fatura grande demais não tem como ser dividida e precisa ser cadastrada à mão nesta versão.

## Não inclui

- OFX e CSV.
- OCR, PDF com senha.
- Conexão com o banco (Open Finance).

## Impacto

- Backend: dois endpoints novos, sem tabela nova nem migration. Uma dependência nova: `pypdf` (BSD-3).
- Frontend: pasta nova `features/importar-extrato/`, entrada no menu; ajuste dos textos de "Conectar banco" e da home que hoje prometem importação por Open Finance.
