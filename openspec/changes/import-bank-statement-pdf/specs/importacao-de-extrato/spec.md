# Spec Delta

## ADDED Requirements

### Requirement: Prévia do extrato em PDF
O sistema SHALL ler um extrato de conta ou uma fatura de cartão em PDF enviado pelo usuário autenticado e SHALL devolver uma prévia das movimentações com os campos do formulário de lançamento (tipo fixo ou variável, valor, data, descrição, categoria sugerida) e a natureza (receita ou despesa), sem gravar nenhum lançamento.

#### Scenario: Extrato válido
- **WHEN** o usuário envia um PDF com texto contendo uma compra de 45,90 e um salário de 3.000,00
- **THEN** a prévia traz uma despesa de 45,90 e uma receita de 3.000,00, e nada é gravado

#### Scenario: Valor que não está no PDF
- **WHEN** a IA devolve um item com valor que não aparece no texto do PDF
- **THEN** o item não entra na prévia

#### Scenario: Extrato grande demais para uma resposta
- **WHEN** a resposta da IA é cortada pelo limite de tokens
- **THEN** nenhuma prévia é mostrada e o usuário é orientado a dividir o extrato por período

### Requirement: Arquivos recusados
O sistema SHALL recusar, com mensagem específica e sem chamar a IA, arquivo que não é PDF, maior que 5 MB, com mais de 20 páginas, protegido por senha ou sem texto extraível.

#### Scenario: PDF escaneado
- **WHEN** o PDF só tem imagens
- **THEN** a resposta explica que PDFs escaneados não são suportados e a IA não é chamada

### Requirement: Consentimento e minimização
O sistema SHALL exigir consentimento explícito a cada leitura de extrato e SHALL remover CPF, CNPJ, agência, conta, número de cartão e o nome do titular do texto antes de enviá-lo ao provedor. O arquivo SHALL NOT ser armazenado.

#### Scenario: Sem consentimento
- **WHEN** o envio não traz o consentimento
- **THEN** o PDF não é processado e a IA não é chamada

#### Scenario: Dados de identificação
- **GIVEN** um extrato com o CPF 123.456.789-09 no cabeçalho
- **WHEN** o texto é enviado ao provedor
- **THEN** o CPF não está no texto enviado

### Requirement: Importação confirmada pelo usuário
O sistema SHALL criar lançamentos somente a partir dos itens que o usuário confirmar, numa única transação, e SHALL associá-los ao usuário autenticado.

#### Scenario: Usuário desmarca um item
- **GIVEN** uma prévia com 10 itens
- **WHEN** o usuário desmarca 2 e clica em Importar
- **THEN** 8 lançamentos são criados

#### Scenario: Item inválido
- **WHEN** um dos itens confirmados é inválido ou usa categoria de outro usuário
- **THEN** nenhum lançamento é criado

### Requirement: Possíveis repetidos
O sistema SHALL marcar como possível repetido o item com mesma natureza, data e valor de um lançamento já existente do usuário, e a tela SHALL mostrá-lo desmarcado.

#### Scenario: Mesmo extrato duas vezes
- **GIVEN** um extrato já importado
- **WHEN** o usuário envia o mesmo PDF de novo
- **THEN** os itens aparecem desmarcados, com o selo de possível repetido

### Requirement: Limite de uso
O sistema SHALL permitir até 10 leituras de extrato por usuário por dia.

#### Scenario: Limite excedido
- **WHEN** o usuário envia o 11º extrato do dia
- **THEN** a resposta é 429 e a IA não é chamada

### Requirement: Fatura de cartão
Ao ler uma fatura, o sistema SHALL propor cada compra como despesa, SHALL usar o valor da parcela do mês em compras parceladas e SHALL trazer desmarcados o pagamento da fatura e os estornos.

#### Scenario: Compra parcelada
- **WHEN** a fatura traz "Loja X 3/10 100,00"
- **THEN** a prévia traz uma despesa de 100,00 com "3/10" na descrição

#### Scenario: Pagamento da fatura
- **WHEN** o extrato ou a fatura traz o pagamento da fatura do cartão
- **THEN** o item aparece desmarcado, com o selo de pagamento de fatura

### Requirement: Máscara no campo de valor
Os campos de valor de receita, despesa e da revisão da importação SHALL aceitar somente dígitos e SHALL exibir o valor formatado em reais enquanto o usuário digita.

#### Scenario: Letras
- **WHEN** o usuário digita "abc" no valor de uma despesa
- **THEN** o campo não mostra as letras

#### Scenario: Digitação
- **WHEN** o usuário digita "4590"
- **THEN** o campo mostra "45,90" e o lançamento é salvo com 45,90
