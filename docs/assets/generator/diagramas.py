"""Diagramas estruturais (não sequenciais) do Finance Control. Cada função devolve o SVG de um tema."""
from __future__ import annotations

import fc_lib
from fc_lib import largura, quebrar, avisar
from svg_lib import BASE_FLOW, Doc, arrow, chip, header, ico, panel, stage_css, text, lines, node


# ---------------------------------------------------------------- primitivas locais
def card(d, x, y, w, h, ic, title, sub=(), ac="teal", chips=(), num=None, cls="", boxcls="box"):
    """Cartão compacto: tile de ícone à esquerda, título e legenda à direita, chips embaixo."""
    T = d.T
    c = T[ac]
    d.add(f'<g class="{cls}">' if cls else "<g>")
    d.add(f'<rect class="{boxcls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{T["panel"]}" stroke="{T["stroke"]}" stroke-width="1.4"/>')
    d.add(f'<rect x="{x + 14}" y="{y + 14}" width="38" height="38" rx="11" fill="{c}" fill-opacity="{T["tintA"]}" stroke="{c}" stroke-opacity=".5"/>')
    ico(d, ic, x + 22, y + 22, 22, c)
    tx = x + 64
    if largura(title, 14.5, 1.08) > w - 64 - 14:
        avisar(f"card '{title}' largo demais")
    text(d, tx, y + 30, title, "t")
    for i, l in enumerate(sub):
        if largura(l, 12) > w - 64 - 12:
            avisar(f"card '{title}': legenda '{l}' larga demais ({largura(l, 12):.0f}>{w - 76})")
        text(d, tx, y + 50 + i * 15.5, l, "s")
    if num is not None:
        text(d, x + w - 14, y + 26, f"{num:02d}", "num end")
    cx = x + 14
    for label, col in chips:
        cx += chip(d, cx, y + h - 32, label, col) + 6
    d.add("</g>")


def seta2(d, path, cor="teal", dashed=False, sw=2, ida_volta=True):
    """Seta com ponta nas duas extremidades (pedido e resposta) e ponto que percorre."""
    T = d.T
    dash = ' stroke-dasharray="6 6"' if dashed else ""
    ms = f' marker-start="url(#ar-{cor})"' if ida_volta else ""
    d.add(f'<path d="{path}" fill="none" stroke="{T[cor]}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{dash} marker-end="url(#ar-{cor})"{ms} opacity=".9"/>')
    d.add(f'<path class="flow" d="{path}" fill="none" stroke="{T[cor]}" stroke-width="{sw + 1.5}" stroke-linecap="round" stroke-dasharray="1.2 24" pathLength="100"/>')


def pilula(d, cx, cy, linhas, cor="muted"):
    """Rótulo de seta: fundo opaco com 1–2 linhas, centralizado em (cx, cy)."""
    T = d.T
    w = max(largura(l, 11) for l in linhas) + 18
    h = 8 + 14 * len(linhas) + 2
    d.add(f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w:.1f}" height="{h}" rx="9" fill="{T["bg"]}" stroke="{T["stroke"]}" stroke-width="1.2"/>')
    for i, l in enumerate(linhas):
        text(d, f"{cx:.1f}", f"{cy - h / 2 + 15 + i * 14:.1f}", l, "mono mid" if i == 0 else "xs mid",
             f'style="font-size:{11 if i == 0 else 10.5}px;font-weight:{650 if i == 0 else 400};fill:{T[cor] if i == 0 else T["muted"]}"')


def novo(w, h, tema, titulo, desc):
    d = Doc(w, h, tema, titulo, desc)
    d.css += BASE_FLOW
    return d


# ---------------------------------------------------------------- 1. topologia
def topologia(tema):
    d = novo(1120, 690, tema, "Topologia do Finance Control",
             "O navegador (app Angular PWA) baixa o app de uma hospedagem estática e chama a API FastAPI no Render por HTTPS com JWT; "
             "a API usa o PostgreSQL no Neon e chama o provedor de IA escolhido pelo usuário com a chave dele.")
    header(d, "ARQUITETURA · TOPOLOGIA", "Quatro lugares e uma API no meio",
           "Tudo passa pela API: o navegador nunca fala com o banco nem com o provedor de IA.")
    chip(d, 40, 118, "ida e volta = pedido e resposta", "teal")
    panel(d, 24, 150, 262, 215, "Dispositivo do usuário", color=d.T["teal"], icon="celular")
    panel(d, 428, 150, 262, 215, "Hospedagem estática", color=d.T["blue"], icon="nuvem")
    panel(d, 428, 395, 262, 235, "Render · Docker", color=d.T["teal"], icon="servidor")
    panel(d, 834, 395, 262, 235, "Neon", color=d.T["blue"], icon="banco-de-dados")
    panel(d, 834, 150, 262, 215, "Escolhido pelo usuário", color=d.T["violet"], icon="ia-chip", dashed=True)
    node(d, 40, 190, 230, 150, "celular", ["Navegador / PWA"], ["Angular 21 + service worker", "token no localStorage"], "teal")
    node(d, 444, 190, 230, 150, "nuvem", ["Arquivos estáticos"], ["Netlify (netlify.toml)", "ou Cloudflare Pages / Vercel"], "blue")
    node(d, 444, 435, 230, 175, "api", ["API FastAPI"], ["JWT · CORS · /health", "migrations na subida"], "teal",
         chip=[("/api", "teal")])
    node(d, 850, 435, 230, 175, "banco-de-dados", ["PostgreSQL"], ["Neon em produção", "docker compose no local"], "blue")
    node(d, 850, 190, 230, 150, "ia-chip", ["Provedor de IA"], ["Google · Anthropic · OpenAI", "ou genérico (formato OpenAI)"], "violet")
    # setas
    seta2(d, "M272 265 H442", "blue", ida_volta=True)
    pilula(d, 357, 265, ["HTTPS", "baixa o app"], "blue")
    seta2(d, "M155 342 V522 H442", "teal")
    pilula(d, 300, 522, ["HTTPS · JSON", "Authorization: Bearer"], "teal")
    seta2(d, "M676 522 H848", "blue")
    pilula(d, 762, 522, ["SQL · TLS", "asyncpg"], "blue")
    seta2(d, "M676 470 C 770 470, 770 265, 848 265", "violet")
    pilula(d, 762, 368, ["HTTPS", "chave do usuário"], "violet")
    # faixa de fatos
    fatos = [("CORS: lista em CORS_ORIGINS", "teal"), ("JWT HS256 · 60 min", "teal"), ("chave de IA cifrada no banco (Fernet)", "violet"),
             ("limites em memória, por processo", "amber")]
    x = 40
    for label, col in fatos:
        x += chip(d, x, 650, label, col) + 10
    return d.render()


# ---------------------------------------------------------------- 2. camadas do backend
def camadas(tema):
    d = novo(1120, 640, tema, "Camadas do backend",
             "Uma requisição passa por router, service, repository e model até o PostgreSQL. Schemas Pydantic ficam na borda, "
             "dependencies.py monta cada service e erros de domínio viram JSON com message. O pacote ia serve ao service de IA.")
    header(d, "ARQUITETURA · BACKEND", "Router, service, repository, model",
           "Cada camada só conhece a de baixo. As regras vivem no service; o SQL, no repository.")
    T = d.T
    xs = [30, 246, 462, 678, 894]
    # barra de schemas (acima de router e service)
    panel(d, 246, 138, 396, 58, None, color=T["blue"], dashed=True)
    ico(d, "tabela-campos", 262, 152, 24, T["blue"])
    text(d, 296, 163, "schemas/ · Pydantic na borda", "t")
    text(d, 296, 181, "valida a entrada e monta o JSON em camelCase", "s")
    nodes = [("web", ["Cliente HTTP"], ["app Angular", "com Bearer"], "teal"),
             ("api", ["Router"], ["routers/*.py", "HTTP, status, Depends"], "teal"),
             ("camadas", ["Service"], ["services/*.py", "regras de negócio"], "teal"),
             ("tabela-campos", ["Repository"], ["repositories/*.py", "SQL e sessão"], "blue"),
             ("banco-de-dados", ["Model + banco"], ["models/*.py (SQLAlchemy)", "PostgreSQL"], "blue")]
    for i, (ic, t, s, ac) in enumerate(nodes):
        node(d, xs[i], 216, 180, 140, ic, t, s, ac, num=i + 1)
    for i in range(4):
        arrow(d, f"M{xs[i] + 182} 286 H{xs[i + 1] - 4}", "teal" if i < 2 else "blue", flow=True)
    # dependencies
    panel(d, 246, 378, 612, 62, None, color=T["amber"], dashed=True)
    ico(d, "chave", 262, 392, 24, T["amber"])
    text(d, 296, 400, "dependencies.py · monta cada service por requisição", "t")
    text(d, 296, 420, "sessão do banco · usuário logado (JWT + consulta) · limitadores · “hoje” em São Paulo", "s")
    for x in (336, 552, 768):
        d.add(f'<path d="M{x} 358 V378" stroke="{T["amber"]}" stroke-width="1.6" stroke-dasharray="4 4" fill="none"/>')
    # erros
    panel(d, 30, 466, 560, 150, "Erros de domínio → JSON com message", color=T["rose"], icon="alerta")
    text(d, 48, 520, "ErroDominio (exceptions.py) é lançado nos services; um handler em main.py responde JSON.", "s")
    cx, cy = 48, 536
    for lab, col in [("400 negócio", "amber"), ("401 sem token", "rose"), ("403 proibido", "rose"), ("404 não achou", "amber"),
                     ("422 validação", "amber"), ("429 limite · Retry-After", "rose"), ("502 provedor de IA", "violet"), ("503 IA desligada", "violet")]:
        w = 14 + len(lab) * 6.3
        if cx + w > 580:
            cx, cy = 48, cy + 30
        cx += chip(d, cx, cy, lab, col) + 6
    # pacote ia
    panel(d, 610, 466, 480, 150, "app/ia/ · tudo que fala com a IA", color=T["violet"], icon="ia-chip")
    cx, cy = 628, 508
    for lab, col in [("cofre Fernet", "violet"), ("guarda SSRF", "rose"), ("contexto", "blue"), ("verificação de R$", "amber"),
                     ("pesquisa", "violet"), ("extrato (PDF)", "teal"), ("limites", "amber"), ("4 adaptadores", "violet")]:
        w = 14 + len(lab) * 6.3
        if cx + w > 1074:
            cx, cy = 628, cy + 30
        cx += chip(d, cx, cy, lab, col) + 6
    text(d, 628, 592, "chamado só pelos services de IA, nunca direto pelo router", "xs")
    arrow(d, "M552 356 V366 M552 440 V458", "violet", flow=False, dashed=True, marker=False, sw=1.6)
    return d.render()


# ---------------------------------------------------------------- 3. módulos e status
def modulos(tema):
    d = novo(1120, 668, tema, "Mapa de módulos e status",
             "Doze módulos do Finance Control: autenticação, lançamentos, categorias, resumo mensal, meta, investimentos, provedor de IA, "
             "assistente, histórico, importação de PDF (só na dev), administração e conectar banco (apenas preview).")
    header(d, "MÓDULOS · STATUS", "O que existe, e onde", "“na main” = produção. “só na dev” = commitado, ainda não publicado. “preview” = tela sem função.")
    lx = 800
    items = [
        ("cadeado", "Autenticação e contas", ["registro, login, JWT, limite de login", "exclusão da própria conta"], "teal", [("na main", "teal")]),
        ("carteira", "Receitas e despesas", ["CRUD, tipo fixo ou variável,", "categoria e período"], "teal", [("na main", "teal")]),
        ("categoria", "Categorias", ["do sistema (só o Root altera)", "e do próprio usuário"], "teal", [("na main", "teal")]),
        ("relatorio", "Resumo mensal", ["receitas, despesas e economia", "por mês, até 120 meses"], "teal", [("na main", "teal")]),
        ("meta", "Meta de aposentadoria", ["uma por usuário; idade", "calculada pela data de nascimento"], "teal", [("na main", "teal")]),
        ("investimento", "Investimentos e planos", ["carteira modelo por perfil e prazo;", "planos salvos pelo usuário"], "teal", [("na main", "teal")]),
        ("chave", "Provedor de IA", ["chave cifrada, consentimento,", "teste da chave"], "violet", [("na main", "teal")]),
        ("chat", "Assistente (chat)", ["contexto no servidor, valores", "em R$ verificados, pesquisa"], "violet", [("na main", "teal")]),
        ("relogio", "Histórico do chat", ["12 meses de retenção;", "o usuário apaga quando quiser"], "violet", [("na main", "teal")]),
        ("pdf", "Importar extrato (PDF)", ["prévia sem gravar e confirmação", "que grava tudo ou nada"], "amber", [("só na dev", "amber"), ("sem teste real", "rose")]),
        ("root", "Administração (Root)", ["lista usuários e edita categorias", "do sistema; sem dados financeiros"], "teal", [("na main", "teal")]),
        ("banco-de-dados", "Conectar banco", ["Open Finance: só a tela de", "preview, botões “Em breve”"], "rose", [("preview", "rose")]),
    ]
    cw, ch, gx, gy = 340, 112, 20, 16
    x0, y0 = 40, 140
    for i, (ic, t, s, ac, chips) in enumerate(items):
        r, c = divmod(i, 3)
        card(d, x0 + c * (cw + gx), y0 + r * (ch + gy), cw, ch, ic, t, s, ac, chips)
    return d.render()


# ---------------------------------------------------------------- 4. modelo de dados
def _tabela(d, x, y, w, nome, campos, ac="blue", nota=None):
    T = d.T
    c = T[ac]
    lh = 17
    h = 36 + len(campos) * lh + 10
    d.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{T["panel"]}" stroke="{c}" stroke-opacity=".8" stroke-width="1.5"/>')
    d.add(f'<path d="M{x} {y + 30} V{y + 12} a12 12 0 0 1 12 -12 H{x + w - 12} a12 12 0 0 1 12 12 V{y + 30} z" fill="{c}" fill-opacity="{T["tintA"] + 0.06}"/>')
    text(d, x + 12, y + 20, nome, "mono", f'style="font-size:12.5px;font-weight:700;fill:{c}"')
    if nota:
        text(d, x + w - 10, y + 20, nota, "xs end", 'style="font-size:10px"')
    for i, (campo, tipo) in enumerate(campos):
        yy = y + 48 + i * lh
        text(d, x + 12, yy, campo, "mono", 'style="font-size:11.2px"')
        text(d, x + w - 10, yy, tipo, "mono end", f'style="font-size:10.2px;fill:{T["muted"]}"')
        if largura(campo, 11.2) * 1.0 + largura(tipo, 10.2) > w - 36:
            avisar(f"tabela {nome}: '{campo}' + '{tipo}' não cabem")
    return h


def modelo_dados(tema):
    d = novo(1180, 800, tema, "Modelo de dados",
             "Tabelas do PostgreSQL: Usuarios no centro; Despesas, Receitas, Categorias, ConfiguracoesIA, MensagensChat e MetasAposentadoria "
             "apontam para o usuário com exclusão em cascata; PlanosInvestimento guarda o UsuarioId sem chave estrangeira; "
             "CarteirasModelo e suas classes são um catálogo sem dono.")
    header(d, "DADOS · TABELAS", "Tudo aponta para o usuário", "Linha cheia = chave estrangeira. Tracejada rosa = UsuarioId sem chave estrangeira.")
    T = d.T
    W = 276
    xL, xC, xR = 36, 452, 868
    # centro: usuários
    hu = _tabela(d, xC, 150, W, "Usuarios", [("Id", "uuid · PK"), ("Nome", "texto 200"), ("Email", "único"), ("SenhaHash", "bcrypt"),
                                             ("TipoUsuario", "0 Normal · 1 Root"), ("DataCriacao", "data/hora")], "teal")
    # esquerda
    yy = 150
    h_cat = _tabela(d, xL, yy, W, "Categorias", [("Id", "uuid · PK"), ("Nome", "texto 100"), ("Tipo", "0 receita · 1 despesa"),
                                                 ("UsuarioId", "nulo = do sistema")], "blue")
    yy += h_cat + 18
    lanc = [("Id", "uuid · PK"), ("Descricao", "texto 500"), ("Valor", "decimal(18,2)"), ("Data", "data/hora"),
            ("Tipo", "fixo · variável · nulo"), ("CategoriaId", "→ Categorias (SET NULL)"), ("UsuarioId", "→ Usuarios (CASCADE)")]
    h_d = _tabela(d, xL, yy, W, "Despesas", lanc, "blue")
    yy += h_d + 18
    h_r = _tabela(d, xL, yy, W, "Receitas", lanc, "blue", nota="colunas iguais")
    # direita
    yy = 150
    h1 = _tabela(d, xR, yy, W, "ConfiguracoesIA", [("UsuarioId", "→ Usuarios · único"), ("Provedor", "Google·Anthropic·OpenAI·Genérico"),
                                                    ("Modelo", "texto 200"), ("EnderecoBase", "só no genérico"),
                                                    ("ChaveCriptografada", "token Fernet"), ("ChaveFinal4", "4 últimos"),
                                                    ("ConsentimentoEm", "data/hora")], "violet")
    yy += h1 + 18
    h2 = _tabela(d, xR, yy, W, "MensagensChat", [("UsuarioId", "→ Usuarios (CASCADE)"), ("Papel", "0 usuário · 1 assistente"),
                                                  ("Conteudo", "texto"), ("CriadoEm", "apagado após 12 meses")], "violet")
    yy += h2 + 18
    h3 = _tabela(d, xR, yy, W, "MetasAposentadoria", [("UsuarioId", "→ Usuarios · único"), ("DataNascimento", "data"),
                                                       ("IdadeDesejada", "inteiro"), ("RendaMensalDesejada", "decimal")], "blue")
    yy += h3 + 18
    h4 = _tabela(d, xR, yy, W, "PlanosInvestimento", [("UsuarioId", "SEM chave estrangeira"), ("Nome · Objetivo", "texto · enum"),
                                                       ("PerfilRisco · PrazoAnos", "enum · inteiro"),
                                                       ("ValorInicial · Aporte", "decimal"), ("TaxaAnual", "decimal(5,2)")], "amber")
    y_planos = yy + h4 / 2
    # catálogo
    yc = 150 + hu + 40
    text(d, xC, yc + 4, "CATÁLOGO · SEM DONO", "eyebrow", f'style="fill:{T["muted"]};letter-spacing:.16em"')
    hc = _tabela(d, xC, yc + 16, W, "CarteirasModelo", [("Id", "uuid · PK"), ("Nome · Descricao", "texto"), ("PerfilRisco", "enum"),
                                                          ("Objetivo", "enum"), ("PrazoMin · PrazoMax", "anos")], "teal")
    _tabela(d, xC, yc + 16 + hc + 18, W, "CarteirasModeloClasses", [("CarteiraModeloId", "→ Carteiras (CASCADE)"), ("ClasseAtivo", "enum (8 classes)"),
                                                                        ("Percentual", "decimal(5,2)")], "teal")
    # ligações
    def ligar(x1, y1, x2, y2, cor="teal", dashed=False):
        mx = (x1 + x2) / 2
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        d.add(f'<path d="M{x1} {y1} C{mx} {y1}, {mx} {y2}, {x2} {y2}" fill="none" stroke="{T[cor]}" stroke-width="1.8" opacity=".85"{dash}/>')
        d.add(f'<circle cx="{x2}" cy="{y2}" r="3.5" fill="{T[cor]}"/>')
    uy = 150 + 24
    for ty in (150 + h_cat * 0.5,):
        ligar(xC, 200, xL + W, ty)
    ligar(xC, 215, xL + W, 150 + h_cat + 18 + 40)
    ligar(xC, 230, xL + W, 150 + h_cat + 18 + h_d + 18 + 40)
    ligar(xC + W, 200, xR, 150 + 40)
    ligar(xC + W, 215, xR, 150 + h1 + 18 + 30)
    ligar(xC + W, 230, xR, 150 + h1 + 18 + h2 + 18 + 30)
    ligar(xC + W, 245, xR, y_planos, "rose", dashed=True)
    return d.render()


# ---------------------------------------------------------------- 5. barreiras de segurança
def seguranca(tema):
    d = novo(1120, 650, tema, "Doze barreiras de segurança, da mais externa à mais interna",
             "CORS, limite de login, JWT com consulta ao banco, isolamento por dono, chave de IA cifrada, guarda SSRF, consentimento, minimização de dados, "
             "verificação de valores em reais, pesquisa sem dados do usuário, entrada não confiável e gravação atômica.")
    header(d, "SEGURANÇA · BARREIRAS", "Doze barreiras, de fora para dentro", "Onde cada regra vive no código: docs/processo-do-sistema.md.")
    b = [
        ("escudo", "CORS e HTTPS", ["lista em CORS_ORIGINS", "HTTPS nas hospedagens"], "teal"),
        ("relogio", "Limite de login", ["10 por minuto por e-mail,", "antes de conferir a senha"], "amber"),
        ("identidade", "JWT + banco", ["assinatura, prazo e usuário", "ainda existente, a cada pedido"], "teal"),
        ("usuario", "Isolamento por dono", ["tudo filtra pelo id do token;", "Root não lê dados de clientes"], "teal"),
        ("chave", "Chave de IA cifrada", ["Fernet em repouso; nunca", "volta na API nem vai ao log"], "violet"),
        ("bloqueio", "Guarda de SSRF", ["HTTPS, IP público, sem", "redirecionar, resposta ≤ 2 MiB"], "rose"),
        ("check", "Consentimento", ["no cadastro da IA e a cada", "importação de PDF"], "amber"),
        ("mascara", "Minimização", ["chat sem nome e e-mail;", "extrato sem CPF, conta, cartão"], "violet"),
        ("escudo", "Valores em R$ conferidos", ["falha fechada: o texto da IA", "não aparece se não conferir"], "rose"),
        ("globo", "Pesquisa sem dados seus", ["consulta validada e recusada", "se repetir dado privado"], "violet"),
        ("pdf", "Entrada não confiável", ["PDF em memória e limitado;", "texto externo é dado, não ordem"], "amber"),
        ("banco-de-dados", "Gravação atômica", ["importar e excluir conta:", "tudo ou nada, numa transação"], "blue"),
    ]
    cw, ch, gx, gy = 340, 96, 20, 16
    for i, (ic, t, s, ac) in enumerate(b):
        r, c = divmod(i, 3)
        card(d, 40 + c * (cw + gx), 140 + r * (ch + gy), cw, ch, ic, t, s, ac, num=i + 1)
    # seta de profundidade
    d.add(f'<path d="M40 612 H1080" stroke="{d.T["stroke"]}" stroke-width="1.6" stroke-dasharray="3 7"/>')
    text(d, 40, 634, "mais externa", "eyebrow", f'style="fill:{d.T["muted"]};letter-spacing:.16em"')
    text(d, 1080, 634, "mais interna", "eyebrow end", f'style="fill:{d.T["muted"]};letter-spacing:.16em"')
    return d.render()


# ---------------------------------------------------------------- 6. desenvolvimento
def desenvolvimento(tema):
    d = novo(1180, 640, tema, "Fluxo de desenvolvimento",
             "Mudança de comportamento começa por uma spec aprovada em openspec, depois testes, código, commit na branch dev com Conventional Commits "
             "em inglês, pull request de dev para main e deploy. Hoje a dev está três commits à frente da main.")
    header(d, "DESENVOLVIMENTO", "Spec, teste, código, dev, main", "Nunca se commita na main; a dev é o dia a dia.")
    T = d.T
    steps = [("editor", "Spec aprovada", ["openspec/changes/", "proposal e design"], "amber"),
             ("teste", "Testes", ["pytest (backend)", "Vitest (frontend)"], "teal"),
             ("api", "Código", ["router → service →", "repository → model"], "teal"),
             ("git-branch", "Commit na dev", ["Conventional Commits", "em inglês"], "blue"),
             ("bandeira", "Pull request", ["dev → main", "main = produção"], "blue"),
             ("nuvem", "Deploy", ["Render e Netlify", "gatilho: a definir"], "rose")]
    w, gap, x0, y0 = 170, 16, 40, 140
    for i, (ic, t, sub, ac) in enumerate(steps):
        node(d, x0 + i * (w + gap), y0, w, 140, ic, [t], sub, ac, num=i + 1)
        if i:
            arrow(d, f"M{x0 + i * (w + gap) - gap + 1} {y0 + 70} H{x0 + i * (w + gap) - 2}", "teal", flow=False, sw=2.2)
    # branches
    text(d, 40, 330, "BRANCHES · ESTADO ATUAL", "eyebrow", f'style="fill:{T["muted"]};letter-spacing:.16em"')
    ym, yd = 400, 520
    d.add(f'<path d="M150 {ym} H1140" stroke="{T["teal"]}" stroke-width="3" stroke-linecap="round"/>')
    d.add(f'<path d="M150 {yd} H1140" stroke="{T["blue"]}" stroke-width="3" stroke-linecap="round"/>')
    ico(d, "git-branch", 40, ym - 12, 24, T["teal"]); text(d, 72, ym + 5, "main", "t")
    text(d, 72, ym + 24, "produção", "xs")
    ico(d, "git-branch", 40, yd - 12, 24, T["blue"]); text(d, 72, yd + 5, "dev", "t")
    text(d, 72, yd + 24, "dia a dia", "xs")
    # merge anterior
    d.add(f'<path d="M330 {yd} C330 {yd - 50}, 400 {ym + 50}, 400 {ym}" fill="none" stroke="{T["amber"]}" stroke-width="2.4"/>')
    d.add(f'<circle cx="400" cy="{ym}" r="9" fill="{T["panel"]}" stroke="{T["amber"]}" stroke-width="3"/>')
    text(d, 400, ym - 20, "PR #12 · merge dev → main", "s mid", 'style="font-weight:650"')
    text(d, 400, ym + 34, "última entrega em produção", "xs mid")
    d.add(f'<circle cx="330" cy="{yd}" r="7" fill="{T["panel"]}" stroke="{T["blue"]}" stroke-width="3"/>')
    commits = [(560, "feat(finance)", "máscara de valor"), (780, "feat(import)", "extrato e fatura em PDF"), (1000, "fix(finance)", "data local nos lançamentos")]
    for cx, a, b2 in commits:
        d.add(f'<circle cx="{cx}" cy="{yd}" r="9" fill="{T["panel"]}" stroke="{T["blue"]}" stroke-width="3"/>')
        text(d, cx, yd + 34, a, "mono mid", f'style="font-size:12px;font-weight:700;fill:{T["blue"]}"')
        text(d, cx, yd + 52, b2, "xs mid")
    # colchete "à frente"
    d.add(f'<path d="M545 {yd - 28} H1015" stroke="{T["amber"]}" stroke-width="1.8" stroke-dasharray="5 5"/>')
    d.add(f'<path d="M545 {yd - 34} V{yd - 22} M1015 {yd - 34} V{yd - 22}" stroke="{T["amber"]}" stroke-width="1.8"/>')
    chip(d, 710, yd - 62, "3 commits à frente da main", "amber")
    return d.render()


# ---------------------------------------------------------------- 7. folha de ícones
def icones(tema):
    from icons_base import ICONS
    usados = ["usuario", "root", "celular", "web", "nuvem", "servidor", "api", "banco-de-dados", "ia-chip", "chat", "globo", "busca",
              "chave", "cadeado", "escudo", "identidade", "mascara", "bloqueio", "check", "alerta", "relogio", "funil", "olho",
              "pdf", "carteira", "receita", "despesa", "categoria", "relatorio", "meta", "investimento", "moeda", "camadas",
              "tabela-campos", "git-branch", "teste", "editor", "bandeira", "container", "lixeira", "raio"]
    cols, cw, chh = 7, 150, 104
    rows = -(-len(usados) // cols)
    d = novo(cols * cw + 80, 150 + rows * chh + 30, tema, "Família de ícones do Finance Control",
             f"{len(usados)} ícones de traço, grade 24 por 24, usados nos diagramas e GIFs da documentação.")
    header(d, "DESIGN SYSTEM · ÍCONES", "Uma família, um traço", "Grade 24×24, traço 1,75, pontas arredondadas, sem preenchimento.")
    T = d.T
    for i, nome in enumerate(usados):
        r, c = divmod(i, cols)
        x, y = 40 + c * cw, 130 + r * chh
        ac = ["teal", "blue", "violet", "amber", "rose"][i % 5]
        d.add(f'<rect x="{x}" y="{y}" width="{cw - 14}" height="{chh - 14}" rx="14" fill="{T["panel"]}" stroke="{T["stroke"]}" stroke-width="1.3"/>')
        d.add(f'<rect x="{x + (cw - 14) / 2 - 22}" y="{y + 12}" width="44" height="44" rx="12" fill="{T[ac]}" fill-opacity="{T["tintA"]}" stroke="{T[ac]}" stroke-opacity=".5"/>')
        ico(d, nome, x + (cw - 14) / 2 - 13, y + 21, 26, T[ac])
        text(d, f"{x + (cw - 14) / 2}", y + 76, nome, "mono mid", 'style="font-size:11px"')
    return d.render()
