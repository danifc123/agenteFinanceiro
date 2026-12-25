"""Biblioteca do Finance Control: ícones do domínio + diagrama de sequência animado.

Estende `svg_lib.py` (paleta já trocada para as variáveis --fc-* do app). O mesmo código gera:
  - o SVG denso (modo "svg"), em dark e light, para os diagramas do README e dos docs;
  - a fonte do GIF (modo "gif"): fundo plano, fontes maiores e largura de celular.
"""
from __future__ import annotations

import html
import sys

import svg_lib
from icons_base import ICONS
from svg_lib import BASE_FLOW, Doc, MONO, SANS, THEMES, chip, esc, header, ico, node, panel, text

# ---------------------------------------------------------------- ícones do domínio
# Grade 24x24, traço 1,75, pontas e junções arredondadas, sem preenchimento (mesma família do base).
ICONS.update({
    "root": '<path d="M12 3l7.5 3v5.6c0 4.5-3.1 7.9-7.5 9.4-4.4-1.5-7.5-4.9-7.5-9.4V6z"/><circle cx="12" cy="10" r="2.2"/><path d="M8.2 16c.8-1.6 2.2-2.4 3.8-2.4s3 .8 3.8 2.4"/>',
    "globo": '<circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.6 2.4 3.8 5.3 3.8 8.5s-1.2 6.1-3.8 8.5c-2.6-2.4-3.8-5.3-3.8-8.5S9.4 5.9 12 3.5z"/>',
    "busca": '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5"/>',
    "chat": '<path d="M4 6.5A2.5 2.5 0 0 1 6.5 4h11A2.5 2.5 0 0 1 20 6.5v7a2.5 2.5 0 0 1-2.5 2.5H11l-4.5 4v-4H6.5A2.5 2.5 0 0 1 4 13.5z"/><path d="M8.5 9h7M8.5 12h4"/>',
    "celular": '<rect x="7" y="2.8" width="10" height="18.4" rx="2.6"/><path d="M10.5 18h3"/>',
    "servidor": '<rect x="3.5" y="4" width="17" height="6.5" rx="2"/><rect x="3.5" y="13.5" width="17" height="6.5" rx="2"/><path d="M7 7.2h.01M7 16.8h.01M11 7.2h6M11 16.8h6"/>',
    "nuvem": '<path d="M7.5 18.5a4.5 4.5 0 0 1-.9-8.9 6 6 0 0 1 11.2 1.5 3.8 3.8 0 0 1-.8 7.4z"/>',
    "carteira": '<path d="M4 7.5A2.5 2.5 0 0 1 6.5 5H18v3"/><rect x="4" y="8" width="16.5" height="11.5" rx="2.5"/><path d="M16 13.8h.01"/>',
    "receita": '<path d="M12 4v11M7.8 11l4.2 4.2 4.2-4.2"/><path d="M5 19.5h14"/>',
    "despesa": '<path d="M12 15V4M7.8 8.2L12 4l4.2 4.2"/><path d="M5 19.5h14"/>',
    "meta": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12h.01"/>',
    "investimento": '<path d="M3.5 17l5.5-5.5 4 4L20.5 8"/><path d="M15 8h5.5v5.5"/>',
    "categoria": '<path d="M3.5 12.2V5.5a2 2 0 0 1 2-2h6.7l8.3 8.3a2 2 0 0 1 0 2.8l-6.4 6.4a2 2 0 0 1-2.8 0z"/><path d="M8 8h.01"/>',
    "relogio": '<circle cx="12" cy="13" r="7.5"/><path d="M12 9v4l2.5 1.5M9.5 3h5"/>',
    "alerta": '<path d="M12 3.8l9 15.4H3z"/><path d="M12 10v4.2M12 17h.01"/>',
    "lixeira": '<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l.8 12.5h9.4L17.5 7"/><path d="M10 11v5M14 11v5"/>',
    "funil": '<path d="M3.5 5h17l-6.5 7.5V19l-4 2v-8.5z"/>',
    "raio": '<path d="M13 2.5L5 13.5h6l-1 8 8-11h-6z"/>',
    "moeda": '<circle cx="12" cy="12" r="8.5"/><path d="M14.6 9.3c-.5-1-1.5-1.6-2.7-1.6-1.5 0-2.6.8-2.6 2 0 3 5.4 1.6 5.4 4.6 0 1.2-1.2 2-2.8 2-1.2 0-2.3-.6-2.8-1.7M12 6v1.7M12 16.3V18"/>',
    "pdf": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/><path d="M8.5 13h7M8.5 16.5h7M8.5 9.5h2.5"/>',
    "enviar": '<path d="M12 15V4M7.8 8.2L12 4l4.2 4.2"/><path d="M5 19.5h14"/>',
    "api": '<path d="M8.5 5.5C6.5 5.5 6 6.7 6 8v2c0 1.3-.7 2-2 2 1.3 0 2 .7 2 2v2c0 1.3.5 2.5 2.5 2.5M15.5 5.5c2 0 2.5 1.2 2.5 2.5v2c0 1.3.7 2 2 2-1.3 0-2 .7-2 2v2c0 1.3-.5 2.5-2.5 2.5"/><path d="M12 9v6M9.5 10.5h5M9.5 13.5h5"/>',
})

# Ícone usado no hero e no cabeçalho da documentação (marca do app: moeda dentro de um escudo).

_CW = 0.56  # largura média de um caractere sans, em múltiplos do tamanho da fonte
AVISOS: list[str] = []


def largura(txt: str, tamanho: float, peso: float = 1.0) -> float:
    return len(txt) * tamanho * _CW * peso


def quebrar(txt: str, max_chars: int) -> list[str]:
    """Quebra por palavras em linhas de até `max_chars` caracteres."""
    linhas: list[str] = []
    atual = ""
    for palavra in txt.split():
        if atual and len(atual) + 1 + len(palavra) > max_chars:
            linhas.append(atual)
            atual = palavra
        else:
            atual = f"{atual} {palavra}".strip()
    if atual:
        linhas.append(atual)
    return linhas


def avisar(msg: str) -> None:
    AVISOS.append(msg)
    print("AVISO:", msg, file=sys.stderr)


# ---------------------------------------------------------------- diagrama de sequência
SVG_MODE = dict(W=1080, mx=120, eyebrow_y=44, head_y=140, card_h=88, card_w=190, lab=14.5, sub=12, note=13,
                cap=14, lane=14.5, lane_sub=11.5, msg_h=62, lab_dy=17, arrow_dy=28, sub_dy=46,
                note_lh=18, note_pad=9, note_icon=16, badge_x=34, cap_h=54, flat=False, title=True)
GIF_MODE = dict(W=760, mx=100, eyebrow_y=30, head_y=50, card_h=90, card_w=170, lab=19.5, sub=15.5, note=17.5,
                cap=18.5, lane=17.5, lane_sub=13.5, msg_h=70, lab_dy=21, arrow_dy=33, sub_dy=54,
                note_lh=23, note_pad=10, note_icon=20, badge_x=26, cap_h=100, flat=True, title=False)

COR_CHIP = {"teal": "pedido", "blue": "banco", "violet": "IA", "amber": "atenção", "rose": "bloqueio"}


def _pct(t: float, total: float) -> float:
    return round(100.0 * t / total, 3)


def sequencia(spec: dict, tema: str, modo: str) -> str:
    """Renderiza o diagrama de sequência animado descrito em `spec`.

    spec: id, titulo, desc, eyebrow, heading, sub, slot (s por etapa), lanes, steps.
      lane = (chave, icone, nome, subtítulo, acento)
      step msg  = dict(tipo='msg',  de, para, label, sub, cor, tracejada, cap)
      step note = dict(tipo='note', em, linhas, cor, icone, cap)   # em = chave da raia ou (chave_a, chave_b)
    """
    G = GIF_MODE if modo == "gif" else SVG_MODE
    W = G["W"]
    lanes = spec["lanes"]
    steps = spec["steps"]
    n = len(lanes)
    idx = {k: i for i, (k, *_r) in enumerate(lanes)}
    mx = G["mx"]
    xs = [mx + i * (W - 2 * mx) / (n - 1) for i in range(n)]

    # ---- alturas
    y = G["head_y"] + G["card_h"] + 18
    rows = []
    for s in steps:
        if s["tipo"] == "msg":
            h = G["msg_h"]
        else:
            h = 2 * G["note_pad"] + len(s["linhas"]) * G["note_lh"] + 18
        rows.append((y, h))
        y += h
    y_end = y + 4
    cap_y = y_end + 14
    H = int(cap_y + G["cap_h"] + 22)

    d = Doc(W, H, tema, spec["titulo"], spec["desc"], flat=G["flat"])
    T = d.T
    D = spec["slot"] * len(steps) + 1.6 + 2.2  # abertura + etapas + pausa
    lead = 1.6
    slot = spec["slot"]
    R = _pct(lead + slot * len(steps) + 1.2, D)  # instante em que tudo começa a se apagar
    kf: list[str] = []
    css: list[str] = [BASE_FLOW, ".cap{opacity:0}.lifeline{stroke-dasharray:3 7}"]

    # ---- cabeçalho
    if G["title"]:
        header(d, spec["eyebrow"], spec["heading"], spec.get("sub"))
        lx = W - 40
        for cor in ("teal", "blue", "violet", "amber", "rose"):
            if any(
                (s.get("cor", "teal") == cor) for s in steps
            ):
                lx -= 14 + len(COR_CHIP[cor]) * 6.4 + 8
                chip(d, lx, 36, COR_CHIP[cor], cor)
    else:
        text(d, 22, G["eyebrow_y"], spec["eyebrow"], "eyebrow", 'style="font-size:12.5px"')

    # ---- linhas de vida
    for i, x in enumerate(xs):
        d.add(f'<line class="lifeline" x1="{x:.1f}" y1="{G["head_y"] + G["card_h"]}" x2="{x:.1f}" y2="{y_end:.1f}" '
              f'stroke="{T["stroke"]}" stroke-width="1.6"/>')

    # ---- raias (cartões)
    cw = min(G["card_w"], (xs[1] - xs[0]) - 12)
    for i, (k, ic, nome, sub, ac) in enumerate(lanes):
        x = xs[i]
        top = G["head_y"]
        d.add(f'<rect x="{x - cw / 2:.1f}" y="{top}" width="{cw:.1f}" height="{G["card_h"]}" rx="14" fill="{T["panel"]}" '
              f'stroke="{T[ac]}" stroke-opacity=".75" stroke-width="1.6"/>')
        tile = 34 if modo == "svg" else 38
        d.add(f'<rect x="{x - tile / 2:.1f}" y="{top + 9}" width="{tile}" height="{tile}" rx="10" fill="{T[ac]}" '
              f'fill-opacity="{T["tintA"]}" stroke="{T[ac]}" stroke-opacity=".5"/>')
        ico(d, ic, x - (tile - 10) / 2, top + 14, tile - 10, T[ac])
        ny = top + 9 + tile + (17 if modo == "svg" else 21)
        text(d, f"{x:.1f}", ny, nome, "t mid", f'style="font-size:{G["lane"]}px"')
        if sub:
            text(d, f"{x:.1f}", ny + (16 if modo == "svg" else 19), sub, "xs mid", f'style="font-size:{G["lane_sub"]}px"')
        if largura(nome, G["lane"], 1.08) > cw - 8:
            avisar(f"{spec['id']}: nome da raia '{nome}' largo demais ({largura(nome, G['lane'], 1.08):.0f}>{cw - 8:.0f})")

    # ---- etapas
    total = len(steps)
    for i, s in enumerate(steps):
        ry, rh = rows[i]
        a = _pct(lead + i * slot, D)
        b = _pct(lead + (i + 1) * slot, D) if i < total - 1 else R
        draw_end = a + _pct(slot * 0.5, D)
        cor = s.get("cor", "teal")
        col = T[cor]
        fade_in = a + 0.4
        kf.append(f"@keyframes g{i}{{0%,{max(a - 0.01, 0):.2f}%{{opacity:0}}{fade_in:.2f}%,{b:.2f}%{{opacity:1}}"
                  f"{min(b + 0.6, 99):.2f}%,{R:.2f}%{{opacity:.82}}{min(R + 2.4, 99.5):.2f}%,100%{{opacity:0}}}}")
        css.append(f".g{i}{{animation:g{i} {D:.2f}s linear infinite}}")
        # legenda
        kf.append(f"@keyframes c{i}{{0%,{max(a - 0.01, 0):.2f}%{{opacity:0}}{fade_in:.2f}%,{max(b - 0.4, fade_in):.2f}%{{opacity:1}}"
                  f"{b:.2f}%,100%{{opacity:0}}}}")
        css.append(f".c{i}{{animation:c{i} {D:.2f}s linear infinite}}")

        g = [f'<g class="sq g{i}">']
        d.add(g[0])
        # selo numerado
        by = ry + (G["arrow_dy"] if s["tipo"] == "msg" else rh / 2 - 2)
        d.add(f'<circle cx="{G["badge_x"]}" cy="{by:.1f}" r="{11 if modo == "svg" else 13}" fill="{T["panel"]}" stroke="{col}" stroke-width="1.5"/>')
        text(d, G["badge_x"], f"{by + (4 if modo == 'svg' else 5):.1f}", str(i + 1), "num mid",
             f'style="font-size:{11 if modo == "svg" else 13}px;fill:{col}"')
        if s["tipo"] == "msg":
            x1, x2 = xs[idx[s["de"]]], xs[idx[s["para"]]]
            dirn = 1 if x2 > x1 else -1
            ay = ry + G["arrow_dy"]
            dash = ""
        
            # seta que se desenha
            if s.get("tracejada"):  # tracejado não combina com "desenhar": entra por opacidade
                kf.append(f"@keyframes d{i}{{0%,{max(a - 0.01, 0):.2f}%{{opacity:0}}{draw_end:.2f}%,100%{{opacity:1}}}}")
            else:
                kf.append(f"@keyframes d{i}{{0%,{max(a - 0.01, 0):.2f}%{{stroke-dashoffset:100}}{draw_end:.2f}%,100%{{stroke-dashoffset:0}}}}")
            kf.append(f"@keyframes h{i}{{0%,{max(draw_end - 0.3, 0):.2f}%{{opacity:0}}{draw_end:.2f}%,100%{{opacity:1}}}}")
            kf.append(f"@keyframes p{i}{{0%,{max(a - 0.01, 0):.2f}%{{transform:translateX(0);opacity:0}}{a + 0.1:.2f}%{{transform:translateX(0);opacity:1}}"
                      f"{draw_end:.2f}%{{transform:translateX({x2 - x1 - dirn * 6:.1f}px);opacity:1}}{draw_end + 0.6:.2f}%,100%{{transform:translateX({x2 - x1 - dirn * 6:.1f}px);opacity:0}}}}")
            css.append(f".d{i}{{{'stroke-dasharray:7 6' if s.get('tracejada') else 'stroke-dasharray:100'};animation:d{i} {D:.2f}s linear infinite}}"
                       f".h{i}{{animation:h{i} {D:.2f}s linear infinite}}.p{i}{{animation:p{i} {D:.2f}s linear infinite}}")
            d.add(f'<path class="d{i}" d="M{x1 + dirn * 3:.1f} {ay:.1f} H{x2 - dirn * 9:.1f}" pathLength="100" fill="none" '
                  f'stroke="{col}" stroke-width="{2.6 if modo == "gif" else 2.2}" stroke-linecap="round"{dash}/>')
            d.add(f'<path class="h{i}" d="M{x2:.1f} {ay:.1f} L{x2 - dirn * 11:.1f} {ay - 6:.1f} L{x2 - dirn * 11:.1f} {ay + 6:.1f}z" fill="{col}"/>')
            d.add(f'<circle class="p{i}" cx="{x1 + dirn * 6:.1f}" cy="{ay:.1f}" r="{5 if modo == "svg" else 6}" fill="{col}"/>')
            mid = (x1 + x2) / 2
            lw = largura(s["label"], G["lab"], 1.06)
            if lw / 2 > min(mid, W - mid) - 8:
                avisar(f"{spec['id']} passo {i + 1}: rótulo '{s['label']}' passa da borda")
            text(d, f"{mid:.1f}", ry + G["lab_dy"], s["label"], "t mid", f'style="font-size:{G["lab"]}px;fill:{T["text"]}"')
            if s.get("sub"):
                sw = largura(s["sub"], G["sub"])
                if sw / 2 > min(mid, W - mid) - 8:
                    avisar(f"{spec['id']} passo {i + 1}: sub '{s['sub']}' passa da borda")
                text(d, f"{mid:.1f}", ry + G["sub_dy"], s["sub"], "s mid", f'style="font-size:{G["sub"]}px"')
        else:
            em = s["em"]
            if isinstance(em, tuple):
                cx = (xs[idx[em[0]]] + xs[idx[em[1]]]) / 2
            else:
                cx = xs[idx[em]]
            ls = s["linhas"]
            tw = max(largura(l, G["note"]) for l in ls)
            ic_w = G["note_icon"] + 10
            w = tw + ic_w + 26
            x0 = min(max(cx - w / 2, 56 if modo == "svg" else 52), W - w - 10)
            nh = rh - 16
            d.add(f'<rect x="{x0:.1f}" y="{ry + 4:.1f}" width="{w:.1f}" height="{nh:.1f}" rx="12" fill="{T[cor]}" fill-opacity="{0.15 if tema == "dark" else 0.11}" '
                  f'stroke="{col}" stroke-opacity=".85" stroke-width="1.5"/>')
            ico(d, s.get("icone", "check"), x0 + 11, ry + 4 + (nh - G["note_icon"]) / 2, G["note_icon"], col)
            for j, l in enumerate(ls):
                text(d, f"{x0 + 11 + ic_w:.1f}", f"{ry + 4 + G['note_pad'] + (j + 0.78) * G['note_lh']:.1f}", l, "s",
                     f'style="font-size:{G["note"]}px;fill:{T["text"]}"')
            if x0 + w > W - 6:
                avisar(f"{spec['id']} passo {i + 1}: nota larga demais")
        d.add("</g>")

        # legenda desta etapa
        if modo == "gif" or s.get("cap"):
            lines = quebrar(s["cap"], int((W - 110) / (G["cap"] * _CW)))
            if len(lines) > (2 if modo == "gif" else 1):
                avisar(f"{spec['id']} passo {i + 1}: legenda com {len(lines)} linhas ('{s['cap'][:30]}…')")
            d.add(f'<g class="cap c{i}">')
            d.add(f'<rect x="14" y="{cap_y:.1f}" width="{W - 28}" height="{G["cap_h"]}" rx="14" fill="{T["panel"]}" stroke="{col}" stroke-opacity=".8" stroke-width="1.5"/>')
            d.add(f'<rect x="14" y="{cap_y + 12:.1f}" width="5" height="{G["cap_h"] - 24}" rx="2.5" fill="{col}"/>')
            text(d, 40, f"{cap_y + G['cap_h'] / 2 + 5:.1f}", f"{i + 1:02d}", "num", f'style="font-size:{G["cap"] + 1}px;fill:{col}"')
            top = cap_y + (G["cap_h"] - len(lines) * (G["cap"] + 6)) / 2 + G["cap"] * 0.85
            for j, l in enumerate(lines):
                text(d, 78, f"{top + j * (G['cap'] + 6):.1f}", l, "s", f'style="font-size:{G["cap"]}px;fill:{T["text"]}"')
            d.add("</g>")

    d.css += "\n".join(css)
    d.keyframes += kf
    return d.render()


def salvar(caminho, conteudo: str) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(conteudo, encoding="utf-8", newline="\n")
