# Design

## D1. Dois passos, sem estado no servidor
- `POST /api/importacao/extrato` (o PDF é o corpo da requisição, `application/pdf`; origem `conta` ou `cartao` e consentimento vão na query) devolve a prévia e não grava nada.
- `POST /api/importacao/confirmar` recebe os itens revisados e cria os lançamentos numa única transação. Os itens são revalidados: o cliente não é confiável.
- O PDF não é guardado em disco nem no banco, e o conteúdo dele não vai para log.

## D2. O arquivo é entrada não confiável
- Assinatura `%PDF-` conferida (nome e content-type não bastam).
- Até 5 MB, lido em blocos e interrompido ao passar do limite; até 20 páginas. O Render gratuito tem pouca memória.
- Extração de texto fora do event loop (`asyncio.to_thread`).
- Criptografado, sem texto ou corrompido: erro 400 com mensagem específica.

## D3. Minimização antes do envio
Função pura remove CPF, CNPJ, agência, conta, número de cartão e o nome do titular (o do cadastro). Cada padrão tem teste. A remoção é por padrão de texto e pode não pegar tudo; o aviso na tela não promete anonimização.

## D4. Extração pela IA
- Usa `ProvedorIA.completar` com instrução própria (não a persona do chat), então funciona com qualquer provedor cadastrado. Sem provedor: mesmo erro 400 do chat.
- O texto do extrato é dado, nunca instrução.
- Saída em JSON compacto, validada por inteiro e com falha fechada, no molde de `ia/proposta.py`.
- **Conferência contra o PDF:** um item só entra na prévia se o valor dele aparece no texto extraído. Isso barra valores inventados; data, descrição e sinal ainda dependem da revisão do usuário.
- Linhas de saldo não são movimentações.
- A chamada usa `resposta_longa` (16.384 tokens, 120 s); o chat continua com 4.096 e 60 s.
- `TextoCortado`: erro pedindo para dividir o extrato (ou avisando que a fatura é grande demais). Uma lista parcial nunca é mostrada como completa.

## D5. Prévia
- Cada item traz os campos do formulário atual: `tipo` (fixo ou variável, sugerido pela IA, padrão variável), `valor`, `data`, `descricao`, `categoriaId`; mais a natureza (receita ou despesa).
- Fatura de cartão: cada compra é uma despesa; compra parcelada entra pelo valor da parcela do mês, com "3/10" mantido na descrição; "pagamento da fatura" e estornos vêm desmarcados, com selo. No extrato da conta, o débito do pagamento da fatura também vem desmarcado, com selo, para não contar em dobro quando a fatura for importada.
- Data de compra parcelada: a fatura mostra a data da compra original; o item entra com a data de fechamento ou vencimento da fatura, editável na revisão.
- Categoria sugerida: id de uma categoria visível ao usuário, ou nula.
- Possível repetido: já existe lançamento do usuário com mesma natureza, data e valor. Vem desmarcado, com selo.
- Possível transferência entre contas do próprio usuário: vem desmarcada, com selo.
- A data é gravada da mesma forma que o formulário atual de lançamentos grava, para não mudar de dia por fuso.

## D5b. Máscara de valor
Uma diretiva única para os campos de valor de receita, despesa e revisão: aceita só dígitos e formata em centavos enquanto digita (`4590` → `45,90`), inclusive ao colar. Editar um lançamento existente abre com o valor já formatado.

## D6. Limites
10 leituras de extrato por usuário por dia (`LimitadorDeUso`); até 300 itens por confirmação.

## D7. Dependências
Só `pypdf` (BSD-3), no `pyproject.toml`, de onde o Dockerfile instala. O PDF vai como corpo cru e não como multipart: o limite de tamanho vale durante o envio, o Starlette não grava o arquivo em temporário e `python-multipart` não é necessário.
