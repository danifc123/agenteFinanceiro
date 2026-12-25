"""Especificações das sequências (comunicações entre as partes do sistema).

Cada especificação vem de `docs/processo-do-sistema.md`; a fonte de cada passo está lá.
Os mesmos dados geram o SVG (denso, dark/light) e a fonte do GIF (largura de celular).
"""

NAV = ("nav", "celular", "Navegador", "app Angular · PWA", "teal")
API = ("api", "servidor", "API FastAPI", "Render · /api", "teal")
DB = ("db", "banco-de-dados", "PostgreSQL", "Neon", "blue")
IA = ("ia", "ia-chip", "Provedor de IA", "chave do usuário", "violet")
HOST = ("host", "nuvem", "Hospedagem", "estática (Netlify)", "blue")

REQUISICAO = dict(
    id="sequencia-requisicao",
    titulo="Uma requisição autenticada, de ponta a ponta",
    desc=("Sequência: o navegador baixa o app da hospedagem estática; o interceptor anexa o token Bearer; a API valida "
          "o CORS e o JWT, confere no PostgreSQL que o usuário ainda existe, busca só as despesas dele e devolve JSON."),
    eyebrow="COMUNICAÇÃO · REQUISIÇÃO AUTENTICADA",
    heading="Do app à tela: uma requisição autenticada",
    sub="Netlify serve o app; a API valida o token e só devolve dados do dono dele.",
    slot=1.7,
    lanes=[HOST, NAV, API, DB],
    steps=[
        dict(tipo="msg", de="nav", para="host", label="abre o app (HTTPS)", sub="", cor="teal",
             cap="O navegador pede o app à hospedagem estática."),
        dict(tipo="msg", de="host", para="nav", label="HTML, JS e CSS", sub="PWA com service worker", cor="blue", tracejada=True,
             cap="Só arquivos estáticos. O service worker guarda só eles em cache, nunca respostas da API."),
        dict(tipo="note", em="nav", linhas=["interceptor anexa o token"], cor="amber", icone="chave",
             cap="A cada chamada, o interceptor do Angular acrescenta Authorization: Bearer com o seu token."),
        dict(tipo="msg", de="nav", para="api", label="GET /api/despesas", sub="Authorization: Bearer …", cor="teal",
             cap="Pedido HTTPS para a API. O CORS só aceita as origens da lista CORS_ORIGINS."),
        dict(tipo="note", em="api", linhas=["valida o JWT: assinatura,", "emissor, audiência e prazo"], cor="amber", icone="escudo",
             cap="Sem token válido, a API responde 401 antes de qualquer regra de negócio."),
        dict(tipo="msg", de="api", para="db", label="usuário existe? despesas?", sub="só linhas do seu id", cor="blue",
             cap="Conta apagada invalida o token. O service filtra sempre pelo id que veio do token."),
        dict(tipo="msg", de="db", para="api", label="linhas", sub="", cor="blue", tracejada=True,
             cap="O banco devolve só as despesas do dono do token."),
        dict(tipo="msg", de="api", para="nav", label="200 + JSON camelCase", sub="erro vira { message }", cor="teal", tracejada=True,
             cap="O schema Pydantic monta o JSON. Em erro, a resposta é { message } com o status certo."),
    ],
)

AUTENTICACAO = dict(
    id="sequencia-autenticacao",
    titulo="Login, token e sessão expirada",
    desc=("Sequência: o navegador envia e-mail e senha; a API conta a tentativa (10 por minuto por e-mail), busca o usuário, "
          "confere a senha com bcrypt e devolve um JWT de 60 minutos. O navegador guarda o token. Quando o token expira, "
          "a API responde 401 e o interceptor desloga e abre o login."),
    eyebrow="COMUNICAÇÃO · AUTENTICAÇÃO",
    heading="Login, token e sessão expirada",
    sub="A tentativa é contada antes de a senha ser conferida; um 401 com token desloga.",
    slot=1.6,
    lanes=[NAV, API, DB],
    steps=[
        dict(tipo="msg", de="nav", para="api", label="POST /auth/login", sub="e-mail + senha", cor="teal",
             cap="O navegador envia e-mail e senha para a API."),
        dict(tipo="note", em="api", linhas=["conta a tentativa: 10 por minuto", "por e-mail, exista ou não"], cor="amber", icone="relogio",
             cap="Antes de olhar a senha, a API registra a tentativa. Passou de 10 por minuto: 429 com Retry-After."),
        dict(tipo="msg", de="api", para="db", label="busca o usuário", sub="por e-mail", cor="blue",
             cap="Consulta o usuário pelo e-mail normalizado (minúsculas, sem espaços)."),
        dict(tipo="note", em="api", linhas=["bcrypt confere a senha", "erro: mesma mensagem sempre"], cor="amber", icone="chave",
             cap="E-mail inexistente e senha errada dão a mesma resposta, para não revelar quais contas existem."),
        dict(tipo="msg", de="api", para="nav", label="200 + token JWT", sub="HS256 · 60 minutos", cor="teal", tracejada=True,
             cap="A API devolve o token e os dados do usuário. Não há refresh token."),
        dict(tipo="note", em="nav", linhas=["guarda token e usuário", "no localStorage"], cor="teal", icone="identidade",
             cap="O app guarda a sessão no navegador e entra em /app."),
        dict(tipo="msg", de="nav", para="api", label="GET /api/… com Bearer", sub="a cada requisição", cor="teal",
             cap="Depois, cada chamada leva o token. A API confere o prazo e se o usuário ainda existe."),
        dict(tipo="msg", de="api", para="nav", label="401 sessão inválida", sub="token expirado ou conta apagada", cor="rose", tracejada=True,
             cap="Token vencido ou de conta apagada: 401 com a mensagem { message }."),
        dict(tipo="note", em="nav", linhas=["interceptor desloga e abre", "/login?motivo=expirada"], cor="rose", icone="alerta",
             cap="Um 401 numa chamada que levava token apaga a sessão local e volta ao login. Um 401 do próprio login não desloga."),
    ],
)

CHAT_VERIFICACAO = dict(
    id="sequencia-chat-verificacao",
    titulo="Pergunta ao assistente com verificação de valores em reais",
    desc=("Sequência: o navegador envia a pergunta; a API aplica o limite de 10 por minuto e decifra a chave de IA; monta no servidor "
          "o contexto financeiro do usuário a partir do PostgreSQL, sem nome nem e-mail; chama o provedor de IA com a chave do usuário; "
          "verifica cada valor em reais da resposta contra o que o servidor calculou e bloqueia a resposta se algo não conferir; "
          "salva o que foi exibido e devolve a resposta com o selo de verificação."),
    eyebrow="COMUNICAÇÃO · ASSISTENTE DE IA",
    heading="Pergunta ao assistente, com valores verificados",
    sub="Número em reais que o servidor não calculou bloqueia a resposta.",
    slot=1.75,
    lanes=[NAV, API, DB, IA],
    steps=[
        dict(tipo="msg", de="nav", para="api", label="POST /ia/chat", sub="{ pergunta }", cor="teal",
             cap="Você pergunta. A API só enxerga o seu usuário, pelo token."),
        dict(tipo="note", em="api", linhas=["limite: 10 perguntas por minuto", "decifra a sua chave de IA (Fernet)"], cor="amber", icone="relogio",
             cap="Passou do limite, o provedor nem é chamado. A chave fica cifrada no banco e só é aberta aqui."),
        dict(tipo="msg", de="api", para="db", label="lê os seus dados", sub="12 meses · até 500 lançamentos", cor="blue",
             cap="O servidor monta o contexto: resumo mensal, lançamentos, planos e meta. Nome, e-mail e id não entram."),
        dict(tipo="msg", de="api", para="ia", label="contexto + pergunta", sub="com a chave do usuário", cor="violet",
             cap="Chamada ao provedor que você escolheu. Endereço checado a cada chamada: HTTPS, IP público, sem redirecionar."),
        dict(tipo="msg", de="ia", para="api", label="resposta com {{chaves}}", sub="valores citados por chave", cor="violet", tracejada=True,
             cap="O modelo cita os números por chave, como {{despesas_2026_03}}, em vez de escrever o valor."),
        dict(tipo="note", em=("api", "db"), linhas=["troca cada {{chave}} pelo valor", "que o servidor calculou"], cor="amber", icone="escudo",
             cap="Valor em R$ solto, que o servidor não calculou nem veio na sua pergunta, não passa."),
        dict(tipo="note", em=("api", "db"), linhas=["não conferiu? você não vê o texto", "do modelo: só os valores do sistema"], cor="rose", icone="bloqueio",
             cap="Falha fechada: na dúvida, o sistema mostra os valores certos em vez da resposta da IA."),
        dict(tipo="msg", de="api", para="db", label="salva o que foi exibido", sub="histórico por 12 meses", cor="blue",
             cap="O histórico guarda o texto exibido, nunca a saída crua do modelo."),
        dict(tipo="msg", de="api", para="nav", label="resposta + verificada", sub="selo de conferência", cor="teal", tracejada=True,
             cap="A tela mostra a resposta e o selo. Uma proposta de plano só vira plano se você salvar."),
    ],
)

CHAT_PESQUISA = dict(
    id="sequencia-chat-pesquisa",
    titulo="Pesquisa na internet decidida pela IA, sem dados do usuário",
    desc=("Sequência: a IA responde à pergunta com um pedido de busca; o servidor valida a consulta, recusa se repetir dado do usuário, "
          "confere o limite de 20 por dia e faz uma segunda chamada ao Google só com a consulta; remove links do texto, acrescenta data "
          "e fontes e devolve a resposta sem verificação de valores, com aviso."),
    eyebrow="COMUNICAÇÃO · PESQUISA NA INTERNET",
    heading="A IA pede uma pesquisa; o servidor controla",
    sub="A busca sai só com a consulta: sem seus dados e sem histórico.",
    slot=1.75,
    lanes=[NAV, API, DB, IA],
    steps=[
        dict(tipo="msg", de="nav", para="api", label="POST /ia/chat", sub="“qual a Selic hoje?”", cor="teal",
             cap="Você pergunta normalmente. Quem decide se precisa pesquisar é a IA."),
        dict(tipo="msg", de="api", para="ia", label="contexto + pergunta", sub="primeira chamada", cor="violet",
             cap="A primeira chamada leva seu contexto financeiro para a IA decidir se a resposta exige informação de fora."),
        dict(tipo="msg", de="ia", para="api", label="pede uma pesquisa", sub="<pesquisar>selic hoje</pesquisar>", cor="violet", tracejada=True,
             cap="Em vez de responder, o modelo devolve só um pedido de busca com a consulta."),
        dict(tipo="note", em="api", linhas=["valida a consulta: 5 a 200 letras,", "sem palavra ou número seus"], cor="amber", icone="funil",
             cap="Se a consulta repetir uma descrição, um nome ou um valor dos seus dados, a busca não acontece."),
        dict(tipo="note", em="api", linhas=["limite: 20 pesquisas por dia"], cor="amber", icone="relogio",
             cap="Passou do limite, a IA responde sem pesquisar e avisa."),
        dict(tipo="msg", de="api", para="ia", label="só a consulta", sub="sem dados e sem histórico", cor="violet",
             cap="Segunda chamada, com a ferramenta google_search e outra instrução. Hoje só o provedor Google pesquisa."),
        dict(tipo="msg", de="ia", para="api", label="texto + fontes", sub="páginas consultadas", cor="violet", tracejada=True,
             cap="O provedor devolve o texto e as fontes que usou."),
        dict(tipo="note", em="api", linhas=["tira links do texto", "e acrescenta data e fontes"], cor="teal", icone="globo",
             cap="Só as fontes devolvidas pelo provedor viram link. Links escritos pelo modelo saem."),
        dict(tipo="msg", de="api", para="db", label="salva a resposta", sub="histórico", cor="blue",
             cap="O par pergunta e resposta vai para o histórico."),
        dict(tipo="msg", de="api", para="nav", label="resposta pesquisada", sub="aviso: confira na fonte", cor="amber", tracejada=True,
             cap="A resposta chega com data, fontes e o aviso de que veio da internet. Aqui a verificação de R$ não se aplica."),
    ],
)

IMPORTACAO = dict(
    id="sequencia-importacao",
    titulo="Importação de extrato ou fatura em PDF",
    desc=("Sequência: o navegador envia o PDF como corpo da requisição; a API confere consentimento, provedor e limite diário, valida e "
          "lê o PDF em memória, remove CPF, CNPJ, conta, cartão, e-mail e nome do titular, pede à IA a lista de movimentações, descarta "
          "o que não tem o valor no texto do PDF, marca repetidos no banco e devolve uma prévia sem gravar nada. Só depois da revisão "
          "do usuário, a confirmação grava tudo ou nada em uma transação."),
    eyebrow="COMUNICAÇÃO · IMPORTAÇÃO DE PDF (SOMENTE NA DEV)",
    heading="Do PDF aos lançamentos, com revisão",
    sub="Nada é gravado até você confirmar; o PDF não é guardado.",
    slot=1.5,
    lanes=[NAV, API, DB, IA],
    steps=[
        dict(tipo="msg", de="nav", para="api", label="POST /importacao/extrato", sub="PDF no corpo · consentimento", cor="teal",
             cap="O PDF vai como corpo da requisição, não como formulário. A origem é conta ou cartão."),
        dict(tipo="note", em="api", linhas=["consentimento, provedor e limite:", "10 leituras por dia"], cor="amber", icone="relogio",
             cap="O corpo só é lido depois dessas conferências. Sem consentimento ou provedor: erro 400."),
        dict(tipo="note", em="api", linhas=["lê o PDF em memória: 5 MB,", "20 páginas, sem senha, com texto"], cor="amber", icone="pdf",
             cap="PDF escaneado, protegido por senha ou grande demais é recusado com a mensagem do motivo."),
        dict(tipo="note", em="api", linhas=["remove CPF, CNPJ, conta, cartão,", "e-mail e seu nome"], cor="teal", icone="mascara",
             cap="Redução por padrões de texto, não anonimização: nomes de lojas e de terceiros continuam."),
        dict(tipo="msg", de="api", para="ia", label="texto sem identificação", sub="instrução + categorias", cor="violet",
             cap="Chamada ao provedor do usuário, até 120 segundos. O texto do PDF é tratado como dado, não como ordem."),
        dict(tipo="msg", de="ia", para="api", label="lista JSON", sub="uma linha por movimentação", cor="violet", tracejada=True,
             cap="Qualquer linha fora do formato invalida a resposta inteira. Resposta cortada vira erro, nunca lista parcial."),
        dict(tipo="note", em=("api", "db"), linhas=["cada valor precisa estar no PDF;", "o que não estiver é descartado"], cor="rose", icone="bloqueio",
             cap="A conferência barra valores inventados. Data, descrição e sinal ainda dependem da sua revisão."),
        dict(tipo="msg", de="api", para="db", label="procura repetidos", sub="mesma data, valor e tipo", cor="blue",
             cap="Compara com o que você já lançou, contando: dois cafés iguais não se anulam."),
        dict(tipo="msg", de="api", para="nav", label="prévia: nada gravado", sub="repetidos e estornos desmarcados", cor="teal", tracejada=True,
             cap="Até 300 itens, com selos de repetido, pagamento de fatura, estorno e transferência."),
        dict(tipo="note", em="nav", linhas=["você revisa, edita e marca"], cor="amber", icone="olho",
             cap="A decisão é sua: ajuste valor, data, descrição e categoria, ou desmarque."),
        dict(tipo="msg", de="nav", para="api", label="POST /importacao/confirmar", sub="itens revisados", cor="teal",
             cap="Só agora os itens voltam para a API, que revalida as categorias."),
        dict(tipo="msg", de="api", para="db", label="grava tudo ou nada", sub="uma única transação", cor="blue",
             cap="Receitas e despesas entram juntas. Se algo falhar, nenhuma entra."),
    ],
)

TODAS = [REQUISICAO, AUTENTICACAO, CHAT_VERIFICACAO, CHAT_PESQUISA, IMPORTACAO]
