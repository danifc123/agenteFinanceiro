# Proposal

## Why

Hoje o Finance Control registra receitas e despesas e mostra o resumo mensal, mas o usuário precisa interpretar os números sozinho. Quem está com dificuldade financeira precisa de ajuda para entender para onde o dinheiro vai e como chegar a uma situação em que não dependa mais de trabalhar. A ideia é cada usuário cadastrar o seu próprio provedor de IA (traz a própria chave) e conversar com um assistente especialista em gestão de dinheiro e investimentos, que responde com base nos lançamentos e na meta de aposentadoria dele. Assim o custo da IA fica com quem usa, e o produto pode ser oferecido a outras pessoas sem que o operador pague por nenhuma chamada.

## What Changes

- Cada usuário passa a poder cadastrar, consultar, testar e apagar a configuração do seu provedor de IA (tipo de provedor, modelo e chave de API). Cada usuário tem uma única configuração, e a chave é sempre do próprio usuário.
- Tipos de provedor: Google, Anthropic, OpenAI e "genérico" (qualquer serviço que aceite o formato de requisição da OpenAI, com endereço informado pelo usuário e protegido contra acesso à rede interna).
- Cada usuário passa a poder conversar com um assistente especialista em gestão do dinheiro, economia e investimentos, com a meta de ajudar o usuário a se aposentar sem precisar trabalhar o quanto antes. A persona vale em toda resposta.
- O assistente responde com base nas receitas, despesas, categorias, resumo mensal, investimentos e meta de aposentadoria do próprio usuário, e todo valor citado é verificado contra o cálculo do sistema.
- O assistente é **somente leitura**: não cria, altera nem apaga nenhum dado, e não indica ativo ou produto específico de investimento.
- O histórico da conversa fica guardado no servidor por até 12 meses, e o usuário pode apagá-lo antes.
- O usuário passa a cadastrar a sua meta de aposentadoria (data de nascimento, idade desejada e renda mensal desejada).
- O usuário passa a poder excluir a própria conta e todos os seus dados.
- O uso da IA exige consentimento explícito do usuário, porque os dados financeiros dele são enviados ao provedor que ele escolheu.
- Se a proteção das chaves não estiver configurada no ambiente, só a funcionalidade de IA fica desligada; o resto do sistema continua funcionando.

**Não inclui** (ficam para fatias posteriores):

- Registrar ou alterar lançamentos por conversa.
- Alertas automáticos ou avisos proativos da IA.
- Importação de extrato (CSV/OFX).
- Metas e orçamento por categoria.
- Cobrança ou planos pagos.
- Oferecer ao usuário uma chave de IA do operador.
- Provedores locais (por exemplo, Ollama em localhost).
- Exportação dos dados do usuário (portabilidade prevista na LGPD). Fica para a próxima change; esta cobre só a exclusão.

## Capabilities

### New Capabilities

- `ai-provider`: configuração, por usuário, do provedor de IA (tipo, modelo, chave, endereço do provedor genérico), incluindo teste da chave, consentimento e remoção.
- `ai-assistant-chat`: conversa do usuário com o assistente, com persona fixa, verificação de valores, histórico e limites.
- `retirement-goal`: meta de aposentadoria cadastrada pelo usuário, usada pelo assistente.
- `account-deletion`: exclusão da própria conta e de todos os dados do usuário.

### Modified Capabilities

Nenhuma. O projeto ainda não tem specs em `openspec/specs/`; o comportamento atual de lançamentos, categorias, investimentos e dashboard não muda.

## Impact

- **Backend (FastAPI):** novas rotas sob `/api` para a configuração do provedor, o chat, o histórico, a meta e a exclusão de conta, todas exigindo `Authorization: Bearer` como as demais.
- **Banco:** novas estruturas para a configuração do provedor (com a chave protegida), o histórico das conversas e a meta. Entram por migration Alembic, sem alterar tabelas existentes. A exclusão de conta precisa apagar dados de várias tabelas existentes; a cobertura disso é verificada no design.
- **Frontend (Angular):** telas de configuração do provedor, chat, meta de aposentadoria e exclusão de conta.
- **Configuração do ambiente:** nova variável de ambiente para proteger as chaves em repouso; sem ela, a IA fica desligada.
- **Dependências:** a escolha de bibliotecas (incluindo a `libpersonal`, se couber) fica para o `design.md`, depois da aprovação das specs.
- **Privacidade (LGPD):** dados financeiros, meta e histórico de conversa são dados pessoais e saem do sistema em direção a um terceiro escolhido pelo usuário. Consentimento, apagar a chave, apagar o histórico, retenção de 12 meses e exclusão de conta fazem parte das specs.
- **Segurança:** o endereço do provedor genérico é entrada externa e pode ser usado para forçar o servidor a acessar a rede interna (SSRF); por isso há requisito próprio.
- **Regulação:** o assistente dá orientação sobre investimentos. Não verifiquei a regulação aplicável (CVM). Antes de oferecer o produto a terceiros, isso precisa de revisão de alguém habilitado.
- **Tamanho:** esta change reúne cinco entregas (provedor, chat, histórico, meta, exclusão de conta). Se ficar grande demais para revisar de uma vez, divide-se em changes menores sem reescrever as specs.
