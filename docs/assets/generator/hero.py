"""Fonte do GIF do hero: quatro capacidades acendendo em sequência (largura de celular)."""
from fc_lib import largura, quebrar
import fc_lib
from svg_lib import BASE_FLOW, Doc, chip, ico, stage_css, text


def hero(tema="dark", modo="gif"):
    W, H = 760, 640
    d = Doc(W, H, tema, "Finance Control em quatro passos",
            "Animação conceitual: você lança receitas e despesas, ou importa o PDF do banco; pergunta ao assistente com a sua própria IA; "
            "e cada valor em reais da resposta é conferido pelo servidor.", flat=(modo == "gif"))
    d.css += BASE_FLOW
    T = d.T
    n, D = 4, 13
    stage_css(d, n, D, "amber")
    text(d, 24, 44, "CONTROLE FINANCEIRO · PWA", "eyebrow", 'style="font-size:13px"')
    text(d, 24, 104, "Finance Control", "h1", 'style="font-size:50px"')
    text(d, 24, 140, "Receitas, despesas e um assistente de IA que confere os números.", "s", 'style="font-size:18px;fill:%s"' % T["muted"])
    cards = [("carteira", "Lance", ["receitas e despesas,", "por categoria e mês"], "teal"),
             ("pdf", "Importe", ["extrato ou fatura em PDF,", "revisão antes de gravar"], "amber"),
             ("chat", "Pergunte", ["assistente com a sua", "própria chave de IA"], "violet"),
             ("escudo", "Confie", ["todo valor em R$ é", "conferido pelo servidor"], "rose")]
    cw, ch, gx, gy, x0, y0 = 350, 128, 20, 20, 20, 176
    for i, (ic, t, s, ac) in enumerate(cards):
        r, c = divmod(i, 2)
        x, y = x0 + c * (cw + gx), y0 + r * (ch + gy)
        col = T[ac]
        d.add(f'<g class="nd n{i + 1}">')
        d.add(f'<rect class="box" x="{x}" y="{y}" width="{cw}" height="{ch}" rx="16" fill="{T["panel"]}" stroke="{T["stroke"]}" stroke-width="1.6"/>')
        d.add(f'<rect x="{x + 18}" y="{y + 18}" width="56" height="56" rx="15" fill="{col}" fill-opacity="{T["tintA"]}" stroke="{col}" stroke-opacity=".55"/>')
        ico(d, ic, x + 30, y + 30, 32, col)
        text(d, x + 92, y + 46, t, "t", 'style="font-size:26px"')
        for j, l in enumerate(s):
            text(d, x + 92, y + 74 + j * 22, l, "s", 'style="font-size:16.5px"')
            if largura(l, 16.5) > cw - 92 - 14:
                fc_lib.avisar(f"hero: '{l}' largo")
        text(d, x + cw - 16, y + 30, f"{i + 1:02d}", "num end", 'style="font-size:14px"')
        d.add("</g>")
    caps = ["Você lança receitas e despesas, por categoria, e acompanha o mês.",
            "Ou importa o PDF do extrato ou da fatura e revisa antes de gravar.",
            "Pergunta ao assistente, que usa a sua própria chave de IA.",
            "O servidor confere cada valor em R$; se não bate, a resposta é bloqueada."]
    cy = y0 + 2 * ch + gy + 28
    for i, cap in enumerate(caps):
        col = T[cards[i][3]]
        d.add(f'<g class="cap{i + 1}" style="opacity:0">')
        d.add(f'<rect x="20" y="{cy}" width="{W - 40}" height="92" rx="14" fill="{T["panel"]}" stroke="{col}" stroke-opacity=".85" stroke-width="1.5"/>')
        d.add(f'<rect x="20" y="{cy + 14}" width="5" height="64" rx="2.5" fill="{col}"/>')
        text(d, 44, cy + 52, f"{i + 1:02d}", "num", f'style="font-size:19px;fill:{col}"')
        ls = quebrar(cap, 50)
        for j, l in enumerate(ls):
            text(d, 84, cy + (40 if len(ls) > 1 else 52) + j * 26 + (0 if len(ls) > 1 else 0), l, "s", f'style="font-size:19px;fill:{T["text"]}"')
        d.add("</g>")
    x = 20
    for lab, col in [("Angular PWA", "teal"), ("FastAPI", "teal"), ("PostgreSQL", "blue"), ("IA do próprio usuário", "violet")]:
        x += chip(d, x, H - 46, lab, col) + 8
    return d.render()
