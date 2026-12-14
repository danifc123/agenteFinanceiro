# Spec Delta

## Purpose

Permite que cada usuário cadastre e gerencie o seu próprio provedor de IA (provedor, modelo e chave de API), de forma que a chave seja usada somente para as conversas desse usuário e possa ser removida por ele a qualquer momento.

## ADDED Requirements

### Requirement: Usuário cadastra o seu provedor de IA
O sistema SHALL permitir que o usuário autenticado cadastre uma configuração de provedor de IA contendo provedor, modelo e chave de API. Cada usuário SHALL ter no máximo uma configuração. A chave é sempre do próprio usuário; o sistema SHALL NOT oferecer chave do operador.

#### Scenario: Cadastro bem-sucedido
- **GIVEN** um usuário autenticado sem configuração de provedor
- **WHEN** ele envia provedor, modelo e chave de API válidos e confirma o consentimento
- **THEN** o sistema responde sucesso e a configuração passa a existir para esse usuário

#### Scenario: Segunda configuração
- **GIVEN** um usuário que já tem configuração cadastrada
- **WHEN** ele tenta cadastrar outra configuração em vez de substituir a existente
- **THEN** o sistema recusa e informa que só existe uma configuração por usuário

#### Scenario: Cadastro sem consentimento
- **GIVEN** um usuário autenticado
- **WHEN** ele envia a configuração sem confirmar o consentimento de envio dos dados ao provedor
- **THEN** o sistema recusa o cadastro com erro de validação e não guarda nada

#### Scenario: Campo obrigatório ausente
- **WHEN** o usuário envia a configuração sem a chave de API ou sem o modelo
- **THEN** o sistema recusa com erro de validação que informa qual campo falta

#### Scenario: Cadastro sem autenticação
- **WHEN** uma requisição sem token válido tenta cadastrar uma configuração
- **THEN** o sistema responde 401 e não guarda nada

### Requirement: Provedores aceitos
O sistema SHALL aceitar quatro tipos de provedor: Google, Anthropic, OpenAI e "genérico". Nos três primeiros o endereço é definido pelo sistema. No genérico, o usuário informa o endereço base de qualquer serviço que aceite o mesmo formato de requisição da OpenAI (por exemplo, OpenRouter, Groq, Mistral), o que amplia o número de provedores suportados.

#### Scenario: Provedor fora da lista
- **WHEN** o usuário envia um tipo de provedor que não é Google, Anthropic, OpenAI nem genérico
- **THEN** o sistema recusa com erro de validação que informa os valores aceitos

#### Scenario: Provedor genérico com endereço
- **WHEN** o usuário envia o tipo genérico com um endereço base válido, modelo e chave
- **THEN** o sistema aceita o cadastro

#### Scenario: Provedor genérico sem endereço
- **WHEN** o usuário envia o tipo genérico sem endereço base
- **THEN** o sistema recusa com erro de validação que informa que o endereço é obrigatório

#### Scenario: Endereço em provedor nativo
- **WHEN** o usuário envia o tipo Google, Anthropic ou OpenAI junto com um endereço
- **THEN** o sistema recusa com erro de validação e não guarda nada

### Requirement: Endereço do provedor genérico não alcança a rede interna
O sistema SHALL aceitar para o provedor genérico somente endereços HTTPS e SHALL recusar endereços que resolvam para a rede interna do servidor (loopback, redes privadas, link-local e endereços de metadados de nuvem). A verificação SHALL ocorrer no cadastro, no teste e em cada uso, e o sistema SHALL NOT seguir redirecionamentos para endereços internos. Serviços locais (por exemplo, Ollama em localhost) SHALL NOT ser aceitos.

#### Scenario: Endereço interno
- **WHEN** o usuário informa um endereço que resolve para loopback, rede privada, link-local ou metadados de nuvem
- **THEN** o sistema recusa o cadastro e o teste com erro de validação

#### Scenario: Endereço sem HTTPS
- **WHEN** o usuário informa um endereço que usa HTTP em vez de HTTPS
- **THEN** o sistema recusa o cadastro com erro de validação

#### Scenario: Endereço que passa a resolver para a rede interna depois do cadastro
- **GIVEN** um endereço cadastrado que, no momento do uso, resolve para a rede interna
- **WHEN** o usuário testa ou conversa
- **THEN** o sistema recusa a chamada e informa o motivo

#### Scenario: Redirecionamento para a rede interna
- **GIVEN** um endereço externo cadastrado que responde com redirecionamento para um endereço interno
- **WHEN** o usuário testa ou conversa
- **THEN** o sistema não acessa o endereço interno e informa falha

### Requirement: A chave de API nunca é devolvida
O sistema SHALL NOT devolver a chave de API completa em nenhuma resposta depois do cadastro. Ao consultar a configuração, o sistema SHALL mostrar apenas os últimos 4 caracteres da chave.

#### Scenario: Consulta da configuração
- **GIVEN** um usuário com configuração cadastrada
- **WHEN** ele consulta a própria configuração
- **THEN** a resposta traz provedor, modelo e os últimos 4 caracteres da chave, e não traz a chave completa

#### Scenario: Chave ausente de mensagens de erro
- **WHEN** qualquer operação de provedor falha
- **THEN** a mensagem de erro devolvida ao usuário não contém a chave de API

### Requirement: A chave não aparece em logs
O sistema SHALL NOT registrar a chave de API, nem o conteúdo dos lançamentos financeiros enviados ao provedor, nem o texto das conversas, em nenhum log da aplicação.

#### Scenario: Cadastro e uso da chave
- **WHEN** o usuário cadastra a configuração e depois conversa com o assistente
- **THEN** nenhum registro de log produzido nessas operações contém a chave de API nem o texto das conversas

### Requirement: A chave é protegida em repouso
O sistema SHALL guardar a chave de API de forma que ela não seja legível a partir de uma cópia do banco de dados sozinha.

#### Scenario: Cópia do banco sem a configuração do ambiente
- **GIVEN** uma cópia do banco de dados sem acesso à configuração de ambiente do servidor
- **WHEN** alguém inspeciona o valor guardado da chave
- **THEN** o valor não revela a chave de API

### Requirement: Sem proteção configurada, só a IA fica desligada
Se a configuração de ambiente que protege as chaves estiver ausente ou inválida na subida, o sistema SHALL subir sem erro, manter ativas todas as rotas que não são de IA, desativar todas as rotas de IA e registrar um aviso de log que informa o que falta, sem incluir valores secretos.

#### Scenario: Proteção ausente
- **GIVEN** um servidor iniciado sem a configuração de proteção das chaves
- **WHEN** o servidor sobe e um usuário acessa lançamentos, categorias e dashboard
- **THEN** essas rotas respondem com sucesso, como respondem hoje

#### Scenario: Rotas de IA com proteção ausente
- **GIVEN** um servidor iniciado sem a configuração de proteção das chaves
- **WHEN** um usuário tenta cadastrar provedor ou conversar com o assistente
- **THEN** o sistema responde que a IA está indisponível neste ambiente e nada é guardado nem enviado

### Requirement: Usuário testa a chave
O sistema SHALL permitir que o usuário teste a configuração cadastrada, e o resultado SHALL informar se o provedor aceitou a chave. O teste SHALL terminar em no máximo 10 segundos.

#### Scenario: Chave aceita
- **GIVEN** uma configuração com chave válida no provedor
- **WHEN** o usuário solicita o teste
- **THEN** o resultado informa sucesso

#### Scenario: Chave recusada pelo provedor
- **GIVEN** uma configuração com chave inválida ou revogada
- **WHEN** o usuário solicita o teste
- **THEN** o resultado informa que o provedor recusou a chave, sem expor a chave

#### Scenario: Provedor indisponível
- **GIVEN** um provedor que não responde em 10 segundos
- **WHEN** o usuário solicita o teste
- **THEN** o resultado informa falha por indisponibilidade em até 10 segundos

### Requirement: Usuário substitui e remove a configuração
O sistema SHALL permitir que o usuário substitua a chave ou qualquer outro campo da própria configuração e remova a configuração inteira. Ao remover, o sistema SHALL apagar a chave de forma que ela não possa mais ser recuperada.

#### Scenario: Substituição da chave
- **GIVEN** um usuário com configuração cadastrada
- **WHEN** ele envia uma nova chave de API
- **THEN** o sistema passa a usar a nova chave e a antiga deixa de ser usada

#### Scenario: Remoção
- **GIVEN** um usuário com configuração cadastrada
- **WHEN** ele remove a configuração
- **THEN** a consulta seguinte informa que não há configuração e o chat deixa de funcionar para esse usuário até um novo cadastro

### Requirement: Isolamento entre usuários
O sistema SHALL garantir que cada usuário acesse somente a própria configuração. Tentar ler, alterar, testar ou remover a configuração de outro usuário SHALL se comportar como se ela não existisse.

#### Scenario: Acesso à configuração de outro usuário
- **GIVEN** os usuários A e B, ambos com configuração
- **WHEN** A tenta consultar, alterar, testar ou remover a configuração de B
- **THEN** o sistema responde 404 e nada de B é alterado nem revelado

### Requirement: Limite de testes da chave
O sistema SHALL limitar a 5 testes de chave por usuário por minuto.

#### Scenario: Limite excedido
- **WHEN** o usuário solicita o sexto teste dentro de um mesmo minuto
- **THEN** o sistema responde 429, informa quando poderá tentar de novo e não chama o provedor
