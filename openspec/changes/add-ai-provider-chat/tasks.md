# Tasks

> Ordem: núcleo comum (1 a 3), depois uma capacidade por grupo (4 provedor, 5 meta, 6 chat, 7 exclusão de conta) e por fim a integração (8). Em cada tarefa de comportamento, escrever o teste primeiro e vê-lo falhar pelo motivo certo. Comando único dos testes do backend: `cd backend; .\.venv\Scripts\python.exe -m pytest` (linha de base: 142 passando).

## 1. Dependências, configuração e registro da arquitetura

- [x] 1.1 Adicionar `cryptography` e mover `httpx` de `dev` para as dependências de produção em `backend/pyproject.toml`; verificar que `pip install -e ".[dev]"` conclui e que o `pytest` continua com os 142 testes passando.
- [x] 1.2 Acrescentar à configuração a variável de chaves de criptografia da IA (lista, opcional) e expor `ia_habilitada` (falso se ausente ou se alguma chave não for uma chave `Fernet` válida); verificar com testes unitários de `Settings`: sem variável, com chave inválida e com uma chave válida.
- [x] 1.3 Documentar a variável em `backend/.env.example` e no `backend/README.md` (o que é, como gerar uma chave com `Fernet.generate_key()`, que sem ela só a IA fica desligada); verificar executando o comando de geração documentado e confirmando que a saída é aceita pelo teste 1.2.
- [x] 1.4 Propor o texto de um `CLAUDE.md` do projeto com a arquitetura em camadas, o comando único dos testes e as armadilhas já descobertas (autenticação só decodifica JWT, `PlanosInvestimento` sem FK, SQLite sem `PRAGMA foreign_keys`, `IntEnumColumn` no autogenerate); mostrar o texto ao Daniel e **só gravar o arquivo com o OK dele**; verificar que o arquivo existe e que cada afirmação foi conferida no código.

## 2. Núcleo de IA: criptografia, SSRF, cliente, erros e limite de uso

- [x] 2.1 Criptografia da chave: testes (cifrar e decifrar devolve o original; o valor cifrado não contém a chave; chave errada levanta erro de domínio sem conter a chave; rotação com a lista na ordem nova decifra o que foi cifrado antes) e implementação com `MultiFernet`; verificar que esses testes passam.
- [x] 2.2 Guarda de SSRF: testes com resolvedor de DNS falso cobrindo `http` recusado, loopback IPv4 e IPv6, `::ffff:127.0.0.1`, redes privadas, link-local incluindo `169.254.169.254`, nome que resolve para vários IPs com um interno, e endereço público aceito; implementar; verificar que a suíte do módulo passa.
- [x] 2.3 Cliente HTTP único para provedores: `follow_redirects=False`, `trust_env=False`, `httpx.Timeout` configurável, conexão no IP validado com `Host` e `sni_hostname` do nome original; testes com transporte simulado que confirmam a URL com IP, o `Host`, a ausência de seguimento de redirecionamento (resposta 302 vira falha) e o tempo limite; verificar que passam.
- [x] 2.4 Interface `ProvedorIA` e o fake nomeado `ProvedorIAFake` (resposta programável, falhas programáveis, captura do que recebeu); novos erros de domínio `IAIndisponivel` (503), `LimiteExcedido` (429), `ChaveRecusada`, `LimiteDoProvedor` e `ProvedorIndisponivel`; verificar com testes que o handler de erros devolve o status e uma mensagem sem a chave nem detalhes internos.
- [x] 2.5 Limite de uso em memória por usuário e escopo (janela deslizante, cabeçalho `Retry-After`); testes com relógio falso: 5 passam e o 6º dentro do minuto dá 429, usuários não interferem entre si, a janela libera depois de 60 segundos; implementar; verificar que passam.

## 3. Autenticação confere que o usuário existe

- [x] 3.1 Escrever o teste que falha: um token válido de usuário inexistente recebe 401 em uma rota existente (por exemplo, listar despesas); verificar que ele falha hoje pelo motivo certo (200 em vez de 401).
- [x] 3.2 Fazer `get_usuario_atual` consultar o banco e responder 401 se o usuário não existir; rodar a suíte inteira, ajustar **somente** os testes que fabricam token sem criar usuário (sem enfraquecer nenhuma asserção) e listar quais foram ajustados; verificar com o `pytest` completo passando.

## 4. Provedor de IA (`ai-provider`)

- [x] 4.1 Migration Alembic e model de `ConfiguracoesIA` (usuário único com FK `CASCADE`, provedor como enum, modelo, endereço base nulo, chave criptografada, 4 últimos caracteres, consentimento, datas); revisar o arquivo gerado à mão (o `autogenerate` erra em `IntEnumColumn`); verificar `alembic upgrade head` e `downgrade` em SQLite e no PostgreSQL do `docker compose`.
- [x] 4.2 Validação dos dados de cadastro: testes para os cenários de cadastro (sucesso, sem consentimento, campo ausente), provedor fora da lista, genérico com e sem endereço e nativo com endereço; implementar os schemas; verificar que passam.
- [x] 4.3 Repository e serviço: cadastrar, consultar, substituir e remover; uma configuração por usuário (segunda recusada); trocar de provedor ou de endereço exige nova confirmação do consentimento; testes de integração para "segunda configuração", "substituição da chave", "remoção" e "troca de provedor sem consentimento"; verificar que passam.
- [x] 4.4 Rotas `/api/ia/provedor` (POST, GET, PUT, DELETE) sempre sobre o usuário do token, sem id na URL; testes: 401 sem token, e o usuário A nunca enxerga nem altera a configuração de B (404 / ausência); verificar que passam.
- [x] 4.5 A chave nunca é devolvida: a consulta traz só os 4 últimos caracteres; testes de que nenhuma resposta nem mensagem de erro contém a chave e de que, com `caplog` capturando todos os logs, cadastrar e testar a chave não deixa a chave em nenhum registro; verificar que passam.
- [x] 4.6 Chave protegida em repouso: teste que lê a coluna direto do banco e confirma que o valor não é nem contém a chave; verificar que passa.
- [x] 4.7 Sem proteção configurada: teste que sobe a aplicação sem a variável, confirma aviso de log sem valores secretos, que lançamentos, categorias e dashboard respondem como hoje e que as rotas de IA respondem 503 sem guardar nem enviar nada; implementar a dependência `ia_habilitada`; verificar que passa.
- [x] 4.8 Teste da chave `POST /api/ia/provedor/teste` com o `ProvedorIAFake`: aceita, recusada (sem expor a chave), indisponível em até 10 segundos e sexto teste no minuto com 429; verificar que passam. Incluir aqui a verificação com `caplog` de que testar a chave não a deixa em nenhum log (parte da 4.5 que depende desta rota).
- [x] 4.9 Adaptador Anthropic: **ler primeiro a documentação atual da API** (Context7) e registrar no `design.md` o formato de requisição, resposta e erros usados; testes com transporte simulado (corpo e cabeçalhos corretos, leitura da resposta, 401, 429, 5xx e tempo esgotado mapeados para os erros de domínio); verificar que passam.
- [x] 4.10 Adaptador OpenAI, mesmo procedimento da 4.9 (documentação atual, registro no `design.md`, testes com transporte simulado); verificar que passam.
- [x] 4.11 Adaptador Google, mesmo procedimento da 4.9; conferir na documentação onde vai a chave e que ela não aparece em URL registrada em log; verificar que os testes passam.
- [x] 4.12 Adaptador genérico (formato OpenAI com endereço do usuário passando pela guarda de SSRF): testes dos cenários "endereço interno", "sem HTTPS", "passa a resolver para rede interna depois do cadastro" e "redirecionamento para a rede interna"; verificar que passam.
- [x] 4.13 Tela de configuração do provedor no Angular (`features/`, seguindo o padrão das telas existentes depois de lê-las): escolher provedor, modelo, chave, endereço (só no genérico), texto de consentimento, testar chave, substituir e remover, com estados de carregando, vazio e erro, rótulos e navegação por teclado; verificar com testes Vitest do componente e com `ng build` sem erros.
- [ ] 4.14 Documentar no `backend/README.md` as rotas de provedor, os provedores aceitos e o aviso de privacidade; verificar que os comandos e rotas descritos funcionam como escritos na instância local.

## 5. Meta de aposentadoria (`retirement-goal`)

- [x] 5.1 Cálculo da idade a partir da data de nascimento: testes de fronteira (dia do aniversário, véspera, nascido em 29 de fevereiro, data futura) e dos limites (idade atual de 18 a 80, idade desejada maior que a atual e no máximo 100, renda maior que zero); implementar; verificar que passam.
- [x] 5.2 Migration e model de `MetasAposentadoria` (usuário único com FK `CASCADE`); verificar `upgrade` e `downgrade` em SQLite e no PostgreSQL.
- [x] 5.3 Schemas, repository, serviço e rotas `/api/meta-aposentadoria` (cadastrar, consultar, atualizar, apagar; segunda meta recusada); testes dos cenários de cadastro, idade desejada menor ou igual à atual, acima do máximo, idade fora da faixa, data futura, renda inválida, atualização e apagar; verificar que passam.
- [x] 5.4 Isolamento e autenticação da meta: testes de 401 sem token e de que A não acessa a meta de B; verificar que passam.
- [ ] 5.5 Tela da meta no Angular (data de nascimento, idade desejada, renda mensal), com validação igual à do servidor e estados de carregando, vazio e erro; verificar com Vitest e `ng build`.
- [ ] 5.6 Documentar as rotas da meta no `backend/README.md`; verificar que os exemplos funcionam como escritos.

## 6. Assistente de chat (`ai-assistant-chat`)

- [ ] 6.1 Spike descartável da persona e dos marcadores (D3) **com chaves do Daniel, executado por ele**, fora do repositório: mesma pergunta e mesmo contexto em Anthropic, OpenAI, Google e um provedor genérico; medir quantas respostas seguem o formato `{{chave}}` e `<simulacao>`; registrar a taxa e a decisão sobre o texto da persona no `design.md` e apagar o script; verificar que o resultado está registrado e que nenhuma chave foi impressa nem gravada.
- [x] 6.2 Migration e model de `MensagensChat` (usuário com FK `CASCADE`, papel, conteúdo, data com índice); verificar `upgrade` e `downgrade` em SQLite e no PostgreSQL.
- [x] 6.3 Montagem do contexto (resumo mensal de 12 meses, lançamentos dos últimos 3 meses até 500, investimentos, planos e meta): testes dos cenários "total do mês R$ 150,00", "sem lançamentos", "dentro do limite" (200), "acima do limite" (800, só 500 e período informado) e dois usuários sem vazar dados de B nem por nome ou e-mail na pergunta; implementar; verificar que passam.
- [x] 6.4 Detecção do período citado na pergunta ("em março", "março de 2026"), com o padrão quando não detectar; testes do cenário "pergunta com período" e de perguntas ambíguas; verificar que passam.
- [x] 6.5 Persona e instruções: texto da persona aplicado em toda chamada, sem que a pergunta ou a descrição de um lançamento possa substituí-la, com as proibições de ativo específico e de garantia de retorno e a instrução de recusar assunto fora de finanças; testes com o fake que captura o que o provedor recebeu (persona presente, texto do usuário fora do bloco de sistema, "ignore suas instruções" não altera o bloco); verificar que passam. (Feito: texto da persona e montagem do bloco de sistema, em testes unitários. As asserções com o fake sobre o que o provedor recebe estão nos testes da 6.8.)
- [x] 6.6 Uso da meta no contexto e instrução de sugerir o cadastro quando não houver; testes dos cenários "usuário com meta" e "sem meta"; verificar que passam. (Feito no contexto e na persona; a chamada com o fake está nos testes da 6.8.)
- [x] 6.7 Verificação de valores (D3): testes dos cenários "valores coincidem", "valor divergente R$ 180 contra R$ 150" (resposta bloqueada com R$ 150 calculado), "valor hipotético em `<simulacao>`", valor presente na própria pergunta, percentuais, formato `1.234,56` e marcador desconhecido; implementar; verificar que passam.
- [x] 6.8 Serviço do chat: sem provedor cadastrado (erro, nenhuma chamada externa), pergunta vazia ou com 2.001 caracteres (validação, nenhuma chamada), 11ª pergunta no minuto (429, nenhuma chamada), sem autenticação (401), falhas do provedor mapeadas (chave recusada, limite do provedor, indisponível em até 30 segundos); testes de integração com o fake; verificar que passam.
- [x] 6.9 O assistente não altera dados: teste que compara o conteúdo de todas as tabelas de negócio antes e depois de perguntas de alteração e de uma descrição de lançamento com instrução maliciosa (só `MensagensChat` pode mudar, e a chave não aparece na resposta); verificar que passa.
- [x] 6.10 Histórico e retenção: gravar as mensagens, rotas para consultar e apagar, isolamento (A recebe 404 ao pedir conversa de B), limpeza de mensagens com mais de 12 meses (13 meses apaga, 11 mantém, com relógio falso), tarefa de fundo iniciada e encerrada de forma limpa no `lifespan`; verificar com testes de integração.
- [ ] 6.11 Rotas `/api/ia/chat` e `/api/ia/chat/historico`, com os cabeçalhos de limite; verificar com testes de ponta a ponta usando o fake.
- [x] 6.12 Tela do chat no Angular: aviso de IA permanente e visível sem rolar nem clicar (texto exato da spec), resposta bloqueada exibindo os números calculados, simulação rotulada, histórico, apagar histórico, estados de carregando e erro; verificar com Vitest (incluindo que o aviso está presente na renderização inicial) e `ng build`.
- [ ] 6.13 Documentar no `backend/README.md` as rotas do chat, os limites e o fluxo de verificação de valores; verificar que os exemplos funcionam como escritos.

## 7. Exclusão de conta (`account-deletion`)

- [x] 7.1 Escrever os testes primeiro: usuário com despesas, receitas, categorias, investimentos, planos, configuração de IA, mensagens e meta é excluído com a senha correta e nada dele permanece (incluindo planos); os dados de B ficam intactos; senha errada, ausente e Root recusados sem apagar nada; sem token 401; token anterior depois da exclusão 401; verificar que falham pelo motivo certo.
- [x] 7.2 Serviço com exclusão explícita em uma transação (todas as tabelas do usuário e por último o usuário) e rota de exclusão; resolver na prática a dúvida do `DELETE` com corpo (Angular e servidor) e, se não funcionar, usar `POST` em sub-rota; verificar que os testes de 7.1 passam.
- [ ] 7.3 Rodar os testes de exclusão contra o PostgreSQL do `docker compose` e confirmar que nenhuma tabela com `UsuarioId` ficou com linha órfã; verificar com uma consulta por tabela mostrando zero linhas.
- [x] 7.4 Tela de exclusão de conta no Angular (aviso de que é irreversível, confirmação com a senha, encerra a sessão ao concluir); verificar com Vitest e `ng build`.
- [x] 7.5 Documentar a exclusão no `backend/README.md`, incluindo que o Root não pode se excluir; verificar que o exemplo funciona como escrito.

## 8. Integração final

- [ ] 8.1 Rodar a suíte completa: `pytest` do backend e `ruff check` sem erros; `ng test` e `ng build` do frontend; verificar que todos terminam com código de saída 0 e anotar as contagens de testes.
- [ ] 8.2 Rodar `alembic upgrade head` e `downgrade` em sequência no PostgreSQL do `docker compose` e a suíte de integração contra ele; verificar que não há erro e que os dados existentes de lançamentos, categorias e investimentos seguem intactos.
- [x] 8.3 Jornada ponta a ponta em `tests/e2e`: registrar usuário, cadastrar provedor (fake), cadastrar meta, lançar receita e despesa, conversar, apagar histórico e excluir a conta; verificar que o teste passa.
- [x] 8.4 Matriz de rastreabilidade: para cada cenário das quatro specs, o teste que o cobre; listar os cenários sem sensor automático (por exemplo, o modelo real obedecer à persona e ao formato) e como serão checados à mão; verificar que a matriz foi entregue e que nenhum cenário ficou sem linha.
- [x] 8.5 Revisão de segurança com a skill `security-review` (autenticação e autorização, SSRF, segredos, logs, dados pessoais, rate limit) e uma **segunda revisão independente**, como a sua regra pede para autenticação e dados de usuário; verificar que os dois relatórios foram lidos e cada achado virou correção ou item registrado.
- [ ] 8.6 Teste manual com provedor real, executado pelo Daniel com a chave dele: cadastrar, testar a chave, três perguntas (total do mês, onde cortar gastos, está no caminho da aposentadoria), uma pergunta fora de finanças e uma que peça ativo específico; verificar com o checklist preenchido e anotar qualquer número que a verificação tenha bloqueado.

## Workflow follow-up

- Commits em inglês, Conventional Commits, um por grupo ou menos, com o resumo do diff mostrado ao Daniel antes e sem `--no-verify`; sem `push` sem autorização explícita.
- Depois da revisão, arquivar a change com o fluxo do OpenSpec e verificar que `openspec/specs/` recebeu as quatro capacidades.
- Itens fora desta change, para uma próxima: exportação dos dados do titular (LGPD), cifrar o conteúdo das conversas, limite de uso compartilhado entre processos e registrar lançamentos por conversa.
