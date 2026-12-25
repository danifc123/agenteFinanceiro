# Spec Delta (rascunho)

## ADDED Requirements

### Requirement: Verificação automática em todo PR
O repositório SHALL rodar, em todo pull request e em todo push para `dev` e `main`, os testes do backend, os testes do frontend, `ruff check`, `ruff format --check` e o build de produção do frontend, e SHALL mostrar o resultado de cada um separadamente.

#### Scenario: Arquivo Python fora do formato
- **WHEN** um PR contém um arquivo Python que o `ruff format` reformataria
- **THEN** o job do backend falha apontando o arquivo

#### Scenario: Teste do frontend quebrado
- **WHEN** um PR faz um teste do frontend falhar
- **THEN** o job do frontend falha e o job do backend continua rodando

#### Scenario: PR correto
- **WHEN** um PR passa em todas as verificações
- **THEN** todos os jobs terminam com sucesso

### Requirement: Backend verificado nas versões suportadas
Os testes do backend SHALL rodar em Python 3.13 (versão da imagem de produção) e na versão mínima declarada em `requires-python`.

#### Scenario: Versão mínima incompatível
- **WHEN** o código usa recurso que a versão mínima declarada não tem
- **THEN** o job dessa versão falha, e a mudança corrige o código ou sobe o piso declarado

### Requirement: Contrato da API protegido
O contrato OpenAPI gerado pela aplicação SHALL ser comparado em teste com um arquivo versionado, e qualquer diferença SHALL falhar o teste até que o arquivo seja atualizado por um comando explícito.

#### Scenario: Campo de resposta alterado sem atualizar o contrato
- **WHEN** um PR muda um campo de resposta e não atualiza o arquivo do contrato
- **THEN** o teste de contrato falha mostrando a diferença

#### Scenario: Mudança de contrato intencional
- **WHEN** o autor roda o comando de atualização e commita o novo arquivo
- **THEN** o teste passa e a diferença do contrato fica visível na revisão do PR

#### Scenario: Contrato atual preservado
- **WHEN** esta mudança é aplicada
- **THEN** o arquivo do contrato descreve exatamente as 26 rotas e 44 operações que a `main` publica hoje

### Requirement: Build do backend reprodutível
As dependências do backend instaladas na imagem SHALL vir de um arquivo de lock com versões exatas e hashes, e o CI SHALL falhar se o lock estiver desatualizado em relação ao `pyproject.toml`.

#### Scenario: Dois builds do mesmo commit
- **WHEN** a imagem é construída duas vezes a partir do mesmo commit
- **THEN** as duas instalam as mesmas versões de todas as dependências

#### Scenario: Dependência alterada sem atualizar o lock
- **WHEN** um PR altera uma dependência no `pyproject.toml` e não atualiza o lock
- **THEN** o CI falha pedindo para regenerar o lock

#### Scenario: Imagem continua subindo
- **WHEN** a imagem é construída com o lock
- **THEN** a aplicação inicia e `/health` responde `{"status":"ok"}`

### Requirement: Comportamento do produto inalterado
Esta mudança SHALL NOT alterar o comportamento de nenhuma rota nem de nenhuma tela.

#### Scenario: Suítes existentes
- **WHEN** esta mudança é aplicada
- **THEN** os 1008 testes do backend e os 207 do frontend passam sem alteração
