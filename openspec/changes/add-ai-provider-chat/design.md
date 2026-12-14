# Design

## Context

Motivação e escopo: ver `proposal.md`. Requisitos: ver `specs/`. Este documento só decide **como**.

Estado atual do backend (verificado lendo o código em `backend/app`):

- FastAPI assíncrono em camadas `models/ schemas/ repositories/ services/ routers/`, com injeção em `dependencies.py`. Erros de domínio herdam de `ErroDominio` e viram `{"message": ...}` com o `status_code` da classe (400, 401, 403, 404).
- `get_usuario_atual` em `dependencies.py` **só decodifica o JWT**; não consulta o banco. Um token continua válido até expirar (60 minutos por padrão) mesmo que o usuário não exista mais.
- Receitas, despesas e categorias do usuário têm FK `ON DELETE CASCADE` para `Usuarios`. `PlanoInvestimento.usuario_id` **não tem FK**.
- `database.py` não liga `PRAGMA foreign_keys` (e não há `PRAGMA` em `tests/`), então no SQLite usado pelos testes a cascata provavelmente não é aplicada. Inferido, não executado.
- Não existe rate limit, exclusão de conta, `httpx` como dependência de produção (está só em `dev`) nem biblioteca de criptografia.
- `subtrair_meses` em `services/financeiro.py` já faz aritmética de meses e serve para a janela de 12 meses.
- Frontend: Angular 21, uma pasta por tela em `src/app/features/`, testes com Vitest. Não li o código das telas.

## Goals / Non-Goals

**Goals:**
- Cumprir todos os cenários das quatro specs com o menor número de peças novas.
- Manter a fronteira com provedores de IA isolada e substituível, para testar com um fake nomeado e para acrescentar provedores sem tocar na regra de negócio.
- Ter um único ponto de saída de rede para provedores, onde ficam o SSRF, o tempo limite e a ausência de log de conteúdo.

**Non-Goals:**
- Streaming da resposta, várias conversas simultâneas por usuário, tool calling, RAG com `pgvector` e rotação automática de chave de criptografia.
- Rate limit compartilhado entre várias instâncias do servidor.
- Criptografar o texto das conversas em repouso (ver Riscos).

## Decisions

### D1. Cliente HTTP próprio (`httpx`) com adaptadores, sem SDKs dos provedores
Uma interface `ProvedorIA` (uma operação: dadas as mensagens e o texto de sistema, devolve o texto da resposta) e quatro adaptadores: Google, Anthropic, OpenAI e genérico (formato OpenAI com endereço do usuário). Todos usam o mesmo cliente `httpx.AsyncClient`.

- **Por quê:** o provedor genérico exige de qualquer jeito falar o formato OpenAI por HTTP com endereço arbitrário; com SDKs seriam três dependências, cada uma com a sua pilha HTTP, e o controle de SSRF (D5) teria que ser repetido ou contornado. Com `httpx` há um ponto único de saída.
- **Alternativas:** SDKs oficiais (mais dependências, SSRF difícil de centralizar); LiteLLM (cobre muitos provedores, mas dependência grande e com muita superfície; reavaliar se a lista de provedores nativos crescer).
- **Dependência nova:** `httpx` passa de `dev` para produção. **Precisa da sua aprovação.**
- **Não verificado:** o formato exato de requisição e resposta de cada API (Anthropic, OpenAI, Google), incluindo onde vai a chave. Cada adaptador começa por consultar a documentação atual; não está escrito aqui de memória.
- Confirmado na documentação do `httpx`: `follow_redirects` é `False` por padrão e `timeout` aceita `httpx.Timeout`.

### D2. O sistema monta o contexto; sem tool calling
O backend calcula resumo mensal (12 meses), lançamentos dos últimos 3 meses (até 500, ou o período citado na pergunta), investimentos, planos e meta, e os envia no prompt de sistema junto com a persona. O modelo não chama funções.

- **Por quê:** funciona igual em qualquer provedor (o suporte a tool calling varia, e o genérico é imprevisível), é mais fácil de testar e deixa o servidor decidir exatamente o que sai (spec: "dados enviados em cada pergunta").
- **Alternativas:** tool calling (o modelo busca o que precisa: menos dados enviados, mas depende do provedor e dificulta a verificação de valores).
- **Detecção do período na pergunta** ("em março"): primeira versão com regras simples (mês e ano por extenso ou numérico). Se não detectar, usa o padrão. Pergunta ambígua cai no padrão e a resposta informa o período considerado (já exigido pela spec).

### D3. Verificação de valores por marcadores
O contexto enviado traz cada número calculado com uma chave (por exemplo `total_despesas_2026_03`). A persona instrui o modelo a citar dados do usuário **somente** como `{{chave}}` e a escrever qualquer simulação dentro de `<simulacao>...</simulacao>`. O servidor então:

1. Substitui cada `{{chave}}` pelo valor formatado que ele mesmo calculou (valor correto por construção).
2. Procura valores monetários e percentuais **fora** de marcadores e de blocos `<simulacao>`. Se achar algum que não esteja no texto da pergunta do usuário, aplica a regra da spec: não exibe a resposta, informa que não confirmou os números e mostra os valores calculados.
3. Exibe os blocos `<simulacao>` com o rótulo "simulação, não são dados seus".

- **Por quê:** comparar números livres do texto com o cálculo é frágil (formatação, arredondamento, contas derivadas). Marcadores deixam a parte verificável trivial e o resto explícito. Isso implementa a escolha "o que mais garantir a resposta correta".
- **Alternativas:** só comparar valores por regex (falsos positivos e negativos); mostrar a resposta com aviso (menos rígido, rejeitado na spec).
- **Risco:** depende de o modelo obedecer ao formato. Por isso falha **fechada**: número solto não explicado bloqueia a resposta. Modelos pequenos do provedor genérico podem bloquear com frequência. Ver Riscos e o spike recomendado.

### D4. Proteção da chave com `Fernet`/`MultiFernet`
A chave de API é criptografada com `cryptography` (`MultiFernet`) usando uma lista de chaves de criptografia em variável de ambiente (a primeira cifra; todas decifram, o que permite rotação futura com `rotate`). Guarda-se também os 4 últimos caracteres, calculados no cadastro, para não precisar decifrar ao consultar.

- **Confirmado na documentação:** `MultiFernet` cifra com a primeira chave, decifra com qualquer uma, `rotate` recifra com a primária, e `InvalidToken` sinaliza token inválido.
- **Por quê:** receita pronta, autenticada e sem escolha de modo ou nonce. **Alternativa:** AES-GCM direto (mais controle, mais chance de erro).
- **Sem a variável (ou inválida):** a aplicação sobe, registra aviso sem valores, e uma dependência das rotas de IA responde "IA indisponível neste ambiente" com status 503. Rotas de IA não decifram nada nesse estado.
- A chave só é decifrada no instante da chamada ao provedor e nunca vai a log, mensagem de erro ou resposta.
- **Dependência nova:** `cryptography`. **Precisa da sua aprovação.**

### D5. Guarda de SSRF no cliente único
Antes de cada chamada a endereço genérico: exige `https`; resolve o nome; recusa se **qualquer** IP resolvido não for público (`ipaddress`: loopback, privado, link-local, reservado, multicast; o endereço de metadados de nuvem 169.254.169.254 é link-local). A conexão é feita no IP já validado, mantendo o nome do servidor no `Host` e na verificação TLS pela extensão `sni_hostname`, o que evita que o nome passe a resolver para outro IP entre a checagem e o uso (DNS rebinding). `follow_redirects=False`: qualquer redirecionamento conta como falha. `trust_env=False`, para que variáveis de proxy do ambiente não desviem a chamada.

- **Confirmado na documentação do `httpx`:** a extensão `sni_hostname` e o exemplo de conexão a um IP explícito com `Host` próprio.
- **Alternativas:** validar e chamar pelo nome (vulnerável a rebinding); só firewall de saída (infraestrutura, não vive no código; recomendado **além** disto, quando houver deploy).
- Endereços dos três provedores nativos são constantes do sistema; passam pelo mesmo cliente.
- A validação também roda no cadastro, para o usuário saber logo.

### D6. Dados novos (Alembic; nenhuma tabela existente é alterada)
Seguindo o estilo atual (colunas PascalCase, `IntEnumColumn`, `Uuid`):

| Tabela | Colunas principais |
|---|---|
| `ConfiguracoesIA` | `Id`, `UsuarioId` (único, FK `CASCADE`), `Provedor` (enum), `Modelo`, `EnderecoBase` (nulo), `ChaveCriptografada`, `ChaveFinal4`, `ConsentimentoEm`, `CriadoEm`, `AtualizadoEm` |
| `MensagensChat` | `Id`, `UsuarioId` (FK `CASCADE`, índice), `Papel`, `Conteudo`, `CriadoEm` (índice) |
| `MetasAposentadoria` | `Id`, `UsuarioId` (único, FK `CASCADE`), `DataNascimento` (data), `IdadeDesejada`, `RendaMensalDesejada` (`Numeric(18,2)`), `AtualizadoEm` |

- **Uma conversa contínua por usuário** (`MensagensChat`), em vez de várias conversas: basta para as specs ("abrir o chat e ver a de ontem", "apagar histórico") e é a menor estrutura. Se surgirem várias conversas, acrescenta-se `ConversaId`.
- **Histórico enviado ao provedor:** as últimas 10 mensagens, além do contexto. É decisão de design (não está na spec, não é comportamento observável); ajustável.
- **Não** adiciono FK em `PlanosInvestimento.UsuarioId` nesta change: poderia haver registros órfãos e a migration falharia. A exclusão apaga os planos explicitamente (D9).

### D7. Rate limit em memória, por usuário
Janela deslizante em memória, uma dependência do FastAPI parametrizada por escopo (teste de chave: 5/min; chat: 10/min). Excedeu: `LimiteExcedido` (novo `ErroDominio` com status 429) e cabeçalho `Retry-After`.

- **Por quê:** ~30 linhas, sem dependência, suficiente para uma instância. **Alternativas:** biblioteca pronta (dependência nova), Redis (infra nova).
- **Limite conhecido:** com vários processos, cada um conta separado. Ver Riscos.

### D8. Retenção de 12 meses
Rotina que apaga `MensagensChat` com `CriadoEm` anterior a 12 meses (usando `subtrair_meses`), executada na subida e a cada 24 horas por uma tarefa de fundo iniciada no `lifespan`. O `DELETE` é idempotente, então vários processos rodando juntos não causam erro.

### D9. Exclusão de conta
`DELETE /api/usuarios/{id}` com a senha no corpo, só para o próprio usuário e nunca para o Root. Em **uma transação**, o serviço apaga explicitamente despesas, receitas, categorias do usuário, planos de investimento, mensagens, configuração de IA, meta e, por fim, o usuário. Não depende só da cascata do banco: no SQLite dos testes ela provavelmente não roda, e `PlanosInvestimento` não tem FK.

### D10. Autenticação passa a conferir que o usuário existe
`get_usuario_atual` passa a consultar o banco e responder 401 se o usuário não existir. Necessário para o cenário "token após exclusão de conta".

- **Impacto:** uma consulta por requisição autenticada, em todas as rotas, e alguns testes que fabricam token sem criar usuário podem precisar ser ajustados.
- **Alternativas:** lista de tokens revogados (estado novo) ou encurtar a expiração (não cumpre a spec). Escolhida a consulta, por ser simples e correta.

### D11. Organização do código
Nomes pela área de negócio, como já é o padrão (`financeiro`): `services/ia.py` (configuração e provedores), `services/assistente.py` (chat, contexto, verificação), `services/meta.py`; `repositories/` e `routers/` com os mesmos nomes; `app/ia/` para os adaptadores, o cliente seguro e a persona. Camadas e Repository separado, como hoje. Rotas sob `/api`: `ia/provedor`, `ia/provedor/teste`, `ia/chat`, `ia/chat/historico`, `meta-aposentadoria`.

### D12. Estratégia de testes
- **Unitários:** guarda de SSRF com resolvedor falso, verificação de valores (casos de marcadores, simulação, valor solto, valor da pergunta), criptografia, cálculo de idade e limites da meta, rate limit com relógio falso.
- **Fake nomeado `ProvedorIAFake`** no lugar do provedor real; sem rede nos testes.
- **Integração (SQLite):** isolamento entre usuários (404), 401 sem token, consentimento, histórico, exclusão de conta.
- **Cascata e `PlanosInvestimento`:** a cobertura da exclusão deve ser verificada contra PostgreSQL real (o `docker-compose` já existe), pois o SQLite pode mascarar.
- **Frontend:** Vitest para os serviços e componentes novos.

## Risks / Trade-offs

- **Verificação bloqueia respostas boas** (o modelo não segue o formato) → falha fechada é intencional; mitigar com spike antes de implementar o chat: testar o prompt de persona com os três provedores e um genérico, medir a taxa de bloqueio, e só então fechar o texto da persona.
- **Orientação de investimentos e CVM** → não verificado; revisão por pessoa habilitada antes de oferecer a terceiros. A persona proíbe ativo específico e garantia de retorno, mas isso é prompt, não garantia.
- **Prompt injection via descrição de lançamento** → o assistente é somente leitura (nenhuma ferramenta de escrita existe), então o dano possível é texto errado, e a verificação de valores segura os números. Resíduo: a resposta pode conter texto enganoso sem números.
- **Dados pessoais saindo para o provedor** → consentimento explícito, envio mínimo (D2), chave removível. O provedor tem a política dele; o usuário precisa saber disso na tela de consentimento.
- **Conversas em texto puro no banco** → a spec só exige proteger a chave. Uma cópia do banco expõe conversas (que podem conter finanças). Mitigar depois cifrando `Conteudo` com a mesma infraestrutura; fica de fora por ora.
- **DNS rebinding e SSRF residual** → coberto por D5; complementar com firewall de saída no deploy. Não foi testado contra um ambiente real.
- **Rate limit por processo** → em implantação com vários processos o limite efetivo é maior que o da spec. Para uma instância, ok.
- **Consulta ao banco em toda requisição (D10)** → custo pequeno; medir se virar problema.
- **Cascata e testes em SQLite** → mitigado por exclusões explícitas e teste em PostgreSQL.
- **Escopo grande** → recomendo implementar em ordem: provedor, meta, chat, exclusão de conta. Cada uma entrega valor testável sozinha.

## Migration Plan

1. Uma migration Alembic cria as três tabelas (nenhuma tabela existente muda). Revisar o arquivo gerado antes de aplicar (o `README` do backend já avisa que o `autogenerate` erra em `IntEnumColumn`).
2. Definir a variável de chaves de criptografia no ambiente e documentá-la em `.env.example`. Sem ela, só a IA fica desligada.
3. Implantar backend, depois frontend.
4. **Rollback:** reverter o frontend; remover as rotas de IA; a migration é só de criação, então o `downgrade` apaga as três tabelas (perde configurações, histórico e metas). Não afeta lançamentos, categorias nem investimentos.

## Open Questions

- Provedores nativos e modelo padrão sugerido na tela: lista fechada de modelos ou campo livre? Campo livre é o mínimo e não muda as specs.
- `DELETE` com corpo na exclusão de conta: confirmar que o cliente Angular e o servidor aceitam; se não, usar `POST` em sub-rota. Resolve-se na implementação sem mudar a spec.
- Uso da `libpersonal`: preciso saber o que ela oferece para decidir se substitui alguma peça acima.

## Formato das chamadas aos provedores (registrado na implementação)

### Anthropic (tarefa 4.9) — conferido no SDK oficial via Context7 em 2026-12-14
- **Chamada:** `POST https://api.anthropic.com/v1/messages`, JSON.
- **Corpo:** `model` (texto livre do usuário), `max_tokens` (obrigatório; 1024 na conversa, 8 no teste), `system` (texto) e `messages` (lista de `{role: "user"|"assistant", content: texto}`). Sem `stream`.
- **Cabeçalhos:** `Authorization: Bearer <chave>` e `anthropic-version: 2026-10-21`. O SDK TypeScript atual envia exatamente isso e aceita também `x-api-key`; o valor da versão e a forma de autenticação **precisam ser confirmados com uma chave real** (spike 6.1), pois a documentação consultada não os descreve como REST puro.
- **Resposta:** `content` é uma lista de blocos; o texto está nos blocos `type == "text"` (campo `text`). Blocos de outros tipos são ignorados; sem nenhum bloco de texto é tratado como falha do provedor.
- **Erros (status HTTP → erro de domínio):** 401/403 → `ChaveRecusada`; 429 → `LimiteDoProvedor`; 400/404/422 → `ErroNegocio` pedindo para conferir o modelo; 5xx (inclui 529), outros status, resposta que não é JSON, prazo esgotado e falha de rede → `ProvedorIndisponivel`. O corpo da resposta de erro nunca entra na mensagem. A tradução fica em `app/ia/erros_http.py`, comum aos demais provedores.
- **Não adotado:** retentativas automáticas (o SDK as faz em 408/409/429/5xx); aqui uma falha é devolvida ao usuário, que pode repetir.

### OpenAI (tarefa 4.10) — conferido na especificação OpenAPI oficial via Context7 em 2026-12-14
- **Chamada:** `POST https://api.openai.com/v1/chat/completions`, JSON, `Authorization: Bearer <chave>`.
- **Corpo:** `model` (texto livre do usuário), `max_completion_tokens` (1024 na conversa, 16 no teste) e `messages`, com o `system` como primeira mensagem e depois `user`/`assistant`. Sem `stream`. Usa-se `system` (e não `developer`) por ser o papel aceito também pelos serviços compatíveis do provedor genérico.
- **Por que `max_completion_tokens`:** `max_tokens` é o nome legado; o limite novo inclui os tokens de raciocínio. Por isso o **teste da chave aceita qualquer 2xx**, mesmo sem texto (um modelo de raciocínio pode gastar os 16 tokens pensando).
- **Resposta:** texto em `choices[0].message.content`; `content` nulo, vazio ou não textual na conversa é falha do provedor.
- **Erros:** tradução idêntica à da Anthropic (`app/ia/erros_http.py`).
- **Reuso:** o adaptador recebe `url` e `parametro_limite`; o genérico (4.12) o usa com o endereço do usuário e, provavelmente, `max_tokens`, que é o nome mais aceito pelos serviços compatíveis (a confirmar na 4.12).
- **Pendente de verificação real:** nome do parâmetro e modelos aceitos só se provam com chave real (spike 6.1).

### Google (tarefa 4.11) — conferido na documentação da Gemini API via Context7 em 2026-12-14
- **Chamada:** `POST https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent`, JSON.
- **Onde vai a chave:** no cabeçalho `x-goog-api-key`, **nunca na URL** (a documentação mostra esse cabeçalho nos exemplos). Assim a chave não cai em log de URL; há teste de que a URL não a contém e não tem query.
- **Corpo:** `systemInstruction: {parts: [{text}]}`, `contents` com `role` `user`/`model` (a mensagem `assistant` vira `model`) e `parts: [{text}]`, e `generationConfig.maxOutputTokens` (1024 na conversa, 16 no teste).
- **Resposta:** texto em `candidates[0].content.parts[].text`. Sem candidata, sem texto ou bloqueada por segurança é tratado como falha do provedor.
- **Armadilha confirmada na documentação:** chave inválida volta como **HTTP 400 `INVALID_ARGUMENT`** com `error.details[].reason == "API_KEY_INVALID"`, e não 401. O adaptador lê esse motivo só para classificar (`ChaveRecusada`); outros 400 viram "confira o modelo". O 402 (crédito esgotado) é tratado como limite do provedor.
- **Modelo no caminho da URL:** como é texto livre do usuário, só se aceitam letras, números, ponto, hífen e sublinhado (prefixo opcional `models/`). Validado no cadastro e de novo a cada chamada, para impedir que o usuário altere o caminho (`/`, `?`, `:`, `..`).
- **Teste da chave:** qualquer 2xx basta, como na OpenAI (a Anthropic foi ajustada na mesma tarefa).

### Genérico (tarefa 4.12) — formato OpenAI no endereço do usuário
- **Chamada:** `POST {endereço base}/chat/completions`, `Authorization: Bearer <chave>`. É o adaptador da OpenAI com outra URL e o limite em **`max_tokens`** (nome aceito pela maioria dos serviços compatíveis; a OpenAI usa `max_completion_tokens`). **A confirmar com um serviço real** (spike 6.1/8.6): se algum exigir o outro nome, vira opção da configuração.
- **Endereço aceito:** HTTPS, com host, sem usuário/senha, sem query (`?`) e sem fragmento (`#`). Query e credenciais são recusadas porque a query deslocaria o caminho do chat e credenciais na URL vazariam em registros. Barra final é ignorada. Validado no cadastro e na substituição.
- **Segurança (cenários da spec cobertos por teste):** endereço interno (loopback, redes privadas, link-local, metadados) é recusado no teste e na conversa sem chamar a rede; um nome que passa a resolver para a rede interna depois do cadastro é recusado no uso (a guarda roda a cada chamada); redirecionamento (302/307) não é seguido e vira falha do provedor, sem revelar o destino.
- **Limite conhecido:** a chave do usuário é enviada ao endereço que ele mesmo informou. É a escolha dele, mas vale deixar claro na tela de configuração (aviso de privacidade da 4.13/4.14).

### Contexto do chat (tarefas 6.3 a 6.6)
- **Onde vai:** bloco de sistema = persona + dados do usuário em **JSON**, entre `<dados_do_usuario>` e `</dados_do_usuario>`. A pergunta nunca entra no bloco de sistema (vai como mensagem de usuário). Nome, e-mail e id do usuário **não são enviados** (minimização).
- **Texto digitado pelo usuário** (descrição, categoria, nome de plano) é neutralizado antes de entrar: `{ }` viram `( )`, `<` `>` viram `‹` `›` e quebras de linha viram espaço. Assim ele não forma `{{marcador}}`, não abre `<simulacao>` (bloco isento de verificação, brecha apontada em revisão) e não fecha o bloco de dados.
- **Chaves de valor:** cada número tem uma chave (`despesas_2026_03`, `taxa_poupanca_2026_03`, `l1`..`l500` por lançamento, `total_despesas_periodo`, `plano_1_aporte_mensal`, `meta_renda_mensal`...). O JSON traz `chave` e `valor` formatado em pt-BR (`R$ 1.234,56`, `8,00%`, formatador explícito, sem `locale`).
- **Janela do resumo:** 12 meses **inteiros** (do dia 1º do mês de 12 meses atrás), ampliada até o mês citado se ele for mais antigo.
- **Lançamentos:** até 500 no total (receitas e despesas juntas), dos mais recentes aos mais antigos; busca 501 por tabela só para saber se houve corte (`truncado`). Período considerado = janela pedida; se cortou, = do mais antigo ao mais recente dos 500 enviados.
- **Mês citado:** nome por extenso ("marco" sem cedilha só após `em`, `de`, `do`, `no`, `mes de`), `MM/AAAA` ou `AAAA-MM`. Sem ano vale o mais recente que não seja futuro (o corrente conta). Dois meses diferentes, ou o mesmo mês em anos diferentes, é ambíguo e cai no padrão (últimos 3 meses).
- **Totais do período por categoria** são calculados só sobre os lançamentos enviados; quando houve corte, o JSON marca o escopo como parcial.
- **Limite conhecido:** "hoje" é a data do servidor (não o fuso de Brasília), como na meta.

### Verificação de valores e serviço do chat (tarefas 6.7 e 6.8) — **muda o D3**
- **Decisão do Daniel (A):** valor em reais ou percentual **solto** (fora de `{{chave}}`) é aceito se for igual, em módulo e por tipo, a um valor calculado pelo servidor ou a um valor que está na pergunta. Qualquer outro é divergente e bloqueia a resposta. Marcador com chave inexistente, chaves ou tags soltas e `<simulacao>` aninhada ou sem fechar também bloqueiam (falha fechada). Valores dentro de `<simulacao>` não são verificados e saem com o rótulo "não são dados seus".
- **Limite conhecido da decisão A:** um valor correto citado no lugar errado (ex.: o total de despesas dito como receita) passa. Só os marcadores estritos pegariam isso. Comparar em módulo também deixa "faltaram R$ 50,00" passar quando o calculado é -R$ 50,00.
- **Bloqueio:** a resposta do modelo não é exibida nem gravada. O usuário vê o aviso, os valores solto-divergentes citados, os valores calculados (receitas, despesas e economizado do mês corrente e do mês citado, totais do período e os marcadores que a resposta usou) e o período.
- **Período considerado:** o servidor acrescenta "Período considerado: ..." ao texto exibido e devolve o campo `periodo` (não depende de o modelo lembrar).
- **Histórico:** grava-se pergunta e resposta **exibida** juntas, só em caso de sucesso. Ao provedor vão as 10 últimas mensagens, alternadas, começando por usuário. Valores que apareceram em respostas antigas **não** ficam liberados para citação solta numa pergunta nova (o modelo deve usar os marcadores do contexto atual).
- **Prazo:** 30 s totais na chamada ao provedor (`asyncio.timeout`, que também cobre a resolução de DNS da guarda de SSRF). Resposta vazia conta como falha. Falha inesperada do adaptador vira erro genérico, sem a causa.
- **Cota:** pergunta inválida (vazia ou acima de 2.000 caracteres) é recusada na borda e não consome a cota de 10 por minuto; usuário sem provedor também não consome.

### Histórico e retenção (tarefa 6.10)
- **Rotas:** `GET /api/ia/chat/historico?limite=` (padrão 200, de 1 a 500; devolve as mais recentes em ordem cronológica) e `DELETE /api/ia/chat/historico` (204, idempotente). Não há id de conversa nem de mensagem na URL: o usuário só alcança o próprio histórico. Elas **não dependem de a IA estar ligada no ambiente**: ver e apagar os próprios dados sempre funciona.
- **Retenção:** `app/ia/retencao.py` apaga, de todos os usuários, mensagens com mais de 12 meses. Roda na subida e a cada 24 h numa tarefa do `lifespan`; erro de banco é registrado (aviso) e o ciclo seguinte tenta de novo; o `lifespan` cancela a tarefa ao encerrar. Relógio, intervalo e espera são injetáveis.
- **Spec x design (a decidir):** o cenário "A tenta consultar uma conversa de B → 404" pressupõe um id de conversa na URL, que o design de conversa única (D6) não tem. Cobertura atual: o histórico de A nunca contém nada de B e apagar o de A não toca o de B. Se quiser o 404 literal, é preciso adicionar uma rota por mensagem ou conversa.

## Revisão de segurança (tarefa 8.5)

Duas passadas: (1) checklist da skill `security-review` sobre o código desta change; (2) segunda revisão independente, feita por outro modelo (advisor), que viu o código lido na sessão e apontou o que a primeira não cobria. Achados e destino:

| # | Risco | Sev. | Onde | Destino |
|---|---|---|---|---|
| 1 | Resposta do provedor lida inteira em memória, sem teto: um endereço "genérico" malicioso (ou bomba gzip) esgota a memória do servidor e afeta todos os usuários | Média | `app/ia/cliente_seguro.py` | **Corrigido**: leitura em fluxo com teto de 2 MiB medido já descomprimido. Regressão: 4 testes em `tests/unit/test_ia_cliente_seguro.py` (o primeiro estourou a memória antes do fix) |
| 2 | `/auth/login` e `/auth/registro` sem limite de tentativas. Quem roubar um token conhece o e-mail (está no JWT) e pode adivinhar a senha sem limite. O limite de 5/min da exclusão não fecha isso | Alta | `app/routers/auth.py` | **Registrado** (pré-existente; muda comportamento e precisa de spec). A chave de API nunca é devolvida, então o dano é uso do chat (cota do provedor do usuário) e leitura dos dados dele |
| 3 | Login não roda bcrypt quando o e-mail não existe (tempo revela se existe) e o registro informa e-mail já usado | Baixa | `app/services/usuario.py` | **Registrado** (pré-existente) |
| 4 | Senha inicial do Root é `Root@123` por padrão | Média | `app/config.py` | **Registrado** (já na seção de armadilhas do `CLAUDE.md`). Sugestão: recusar subir com o padrão fora de desenvolvimento |
| 5 | Limitadores de uso (chat, teste de chave, exclusão) são em memória e por processo: com N processos o limite vira N vezes maior; o dicionário cresce com os usuários | Média | `app/ia/limite.py` | **Registrado** (já em "fora desta change": limite compartilhado entre processos) |
| 6 | Texto das conversas e das descrições fica em claro no banco | Média (LGPD) | `MensagensChat` | **Registrado** (já em "fora desta change": cifrar o conteúdo) |
| 7 | A saída do modelo é influenciável por atacante (descrição de lançamento, endereço genérico). A tela do chat deve exibir como texto, nunca por `[innerHTML]` | Média | frontend (4.13/tela do chat, ainda não feito) | **Registrado como requisito da tela**: renderizar a resposta como texto puro |
| 8 | Porta arbitrária aceita no endereço genérico | Baixa | `app/ia/ssrf.py` | **Aceito**: só IP público é permitido, então nada interno é alcançado |
| 9 | `Settings.jwt_key` aparece no `repr` | Baixa | `app/config.py` | **Registrado** (pré-existente; já no `CLAUDE.md`) |
| 10 | bcrypt é síncrono dentro de rota assíncrona (login e agora a exclusão): bloqueia o loop por algumas centenas de ms por chamada (**inferido**, não medido) | Baixa | `app/security.py` | **Registrado** (pré-existente no login) |

Verificado sem achado (cada item com a evidência):
- **IDOR de categoria** (B usar a categoria de A num lançamento): recusado em `LancamentoService._validar_categoria`; teste de regressão preexistente `test_deveria_retornar_400_quando_lancamento_usar_categoria_de_outro_usuario`. Em PostgreSQL, a exclusão de A com categorias referenciadas por B não pôde acontecer por essa validação (inferido; entra na verificação 7.3).
- **Chave em log/URL pelo caminho HTTP real**: a chave do Google vai em cabeçalho (`x-goog-api-key`), o modelo na URL só aceita caracteres seguros; teste novo `tests/unit/test_ia_chave_nao_vaza_em_log_http.py` passa pelos 4 adaptadores, `ClienteSeguro` e httpx com log em DEBUG.
- **JWT**: `decodificar_token` fixa o algoritmo, exige `exp` e `sub` e valida emissor e audiência (`app/security.py`); `get_usuario_atual` confere que o usuário ainda existe.
- **SSRF por IPv6 que embute IPv4** (NAT64, 6to4, mapeado): recusados; teste parametrizado novo em `tests/unit/test_ia_ssrf.py`.
- **SQL**: nenhuma consulta nova usa SQL em texto; a exclusão usa `delete()` do SQLAlchemy.

**Não coberto (declarado):** a segunda passada não viu `contexto.py`, `contexto_assistente.py`, a montagem de URL dos adaptadores (a primeira conferiu só o do Google), o serviço de lançamentos além da validação de categoria, nem `app/security.py` fora de `decodificar_token`. Nenhuma passada testou contra PostgreSQL, com rede real nem com modelo real. Uma terceira passada independente (por exemplo, `/code-review` rodado por você) é decisão sua.
