# Tasks

> Testes usam só PDFs sintéticos, gerados para o teste. Nunca usar nem commitar extrato ou fatura reais.

- [x] 1. Máscara no campo de valor de receita e despesa (diretiva + testes).
- [x] 2. Confirmar e adicionar as dependências (`pypdf`; `python-multipart` não foi necessário).
- [x] 3. Leitura segura do PDF: assinatura, tamanho, páginas, senha, sem texto.
- [x] 4. Remoção de dados de identificação (um teste por padrão).
- [x] 5. Extração pela IA, para conta e para cartão: instruções, parser do JSON, conferência dos valores contra o texto, parcelas, pagamento de fatura, estorno, resposta cortada.
- [x] 6. Endpoint de prévia: consentimento, provedor, limite diário, categorias sugeridas, possíveis repetidos.
- [x] 7. Endpoint de confirmação: transação única, revalidação, categoria do próprio usuário.
- [x] 8. Tela `importar-extrato` com revisão editável; conferir em 390 px; ajustar textos de "Conectar banco" e da home.
- [x] 9. Suites completas, build de produção e teste no navegador com PDF sintético e IA simulada.
- [ ] 10. Teste com um extrato e uma fatura reais, pelo usuário, após o deploy.
