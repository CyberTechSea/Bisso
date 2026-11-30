"""Report statico del laboratorio: un file HTML autonomo, con l'albero e le figure in SVG già disegnati."""
from __future__ import annotations

import html
import json
import math

PALETTE = ["#4fd1e0", "#ffb547", "#c79bff", "#6fdc8c", "#ff7a70", "#f29ad8", "#9ab6ff", "#e8d36a", "#7fe0c8", "#ff9f5a"]


def _foglie(n):
    return [n] if "nome" in n else [x for c in n["c"] for x in _foglie(c)]


def _scala(maxx: float) -> float:
    if maxx <= 0:
        return 0.1
    obiettivo = maxx / 5
    p = 10 ** math.floor(math.log10(obiettivo))
    for m in (1, 2, 5, 10):
        if m * p >= obiettivo:
            return m * p
    return 10 * p


def svg_albero(radice: dict, supporti: dict, gruppi: list[dict], esterni: set[str], titolo: str = "",
               unita: str = "cambiamenti attesi per carattere", larghezza: int = 1000, otu: dict | None = None) -> str:
    otu = otu or {}
    foglie = _foglie(radice)
    H, top, sx, dx = 17, 34, 20, 170
    altezza = top + len(foglie) * H + 56
    maxx = max(f["x"] for f in foglie) or 1.0
    W = larghezza - sx - dx
    X = lambda x: sx + x / maxx * W
    y = {}
    for i, f in enumerate(foglie):
        y[id(f)] = top + i * H

    def ypos(n):
        if id(n) in y:
            return y[id(n)]
        v = (ypos(n["c"][0]) + ypos(n["c"][-1])) / 2
        y[id(n)] = v
        return v
    ypos(radice)
    colore = {}
    for i, g in enumerate(gruppi):
        for m in g["membri"]:
            colore[m] = PALETTE[i % len(PALETTE)]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larghezza} {altezza}" font-family="IBM Plex Mono,Menlo,monospace">',
           f'<rect width="{larghezza}" height="{altezza}" fill="#0b1115"/>',
           f'<text x="{sx}" y="18" font-size="13" fill="#d9e4e8">{html.escape(titolo)}</text>']
    # fasce dei gruppi
    for i, g in enumerate(gruppi):
        ys = [y[id(f)] for f in foglie if f["nome"] in g["membri"]]
        if not ys:
            continue
        c = PALETTE[i % len(PALETTE)]
        out.append(f'<rect x="{sx}" y="{min(ys) - H / 2 + 1}" width="{larghezza - sx - 8}" height="{max(ys) - min(ys) + H - 2}" fill="{c}" fill-opacity="0.07" rx="4"/>')
        xb = larghezza - 34
        out.append(f'<path d="M{xb},{min(ys) - 6} h6 V{max(ys) + 6} h-6" fill="none" stroke="{c}" stroke-width="2"/>')
        out.append(f'<text x="{xb + 10}" y="{(min(ys) + max(ys)) / 2 + 5}" font-size="14" font-weight="700" fill="{c}">{g["nome"]}</text>')

    def disegna(n, xp):
        xn = X(n["x"])
        yn = y[id(n)]
        out.append(f'<path d="M{X(xp):.1f},{yn:.1f} H{xn:.1f}" stroke="#8aa1aa" stroke-width="1.3" fill="none"/>')
        if "nome" in n:
            est = n["nome"] in esterni
            c = "#7d929c" if est else colore.get(n["nome"], "#d9e4e8")
            stile = ' font-style="italic"' if est else ""
            o = otu.get(n["nome"], {})
            out.append(f'<rect x="{xn + 4:.1f}" y="{yn - 4.5:.1f}" width="9" height="9" rx="2" fill="{o.get("colore", "#8a9aa2")}"/>')
            out.append(f'<text x="{xn + 17:.1f}" y="{yn + 4:.1f}" font-size="11" fill="{c}"{stile}><title>{html.escape(n["nome"])}</title>{html.escape(o.get("codice", n["nome"][:42]))}</text>')
            return
        ys = [y[id(c)] for c in n["c"]]
        out.append(f'<path d="M{xn:.1f},{min(ys):.1f} V{max(ys):.1f}" stroke="#8aa1aa" stroke-width="1.3" fill="none"/>')
        sup = supporti.get(n.get("s", ""))
        if sup and n is not radice:
            forte = sup[1] >= 70 or sup[0] >= 70
            et = f'{sup[0]:.0f}/{sup[1]:.0f}'
            peso = ' font-weight="700"' if forte else ""
            colore_et = "#e6f4f7" if forte else "#61747c"
            out.append(f'<text x="{xn - 3:.1f}" y="{yn - 3:.1f}" font-size="9.5" text-anchor="end" fill="{colore_et}"{peso}>{et}</text>')
        for c in n["c"]:
            disegna(c, n["x"])
    for c in radice["c"]:
        disegna(c, radice["x"])
    # barra di scala
    s = _scala(maxx)
    yb = altezza - 26
    out.append(f'<path d="M{sx},{yb} h{s / maxx * W:.1f}" stroke="#d9e4e8" stroke-width="2"/>')
    out.append(f'<path d="M{sx},{yb - 4} v8 M{sx + s / maxx * W:.1f},{yb - 4} v8" stroke="#d9e4e8" stroke-width="1.5"/>')
    out.append(f'<text x="{sx}" y="{yb + 16}" font-size="11" fill="#d9e4e8">{s:g} {html.escape(unita)}</text>')
    out.append(f'<text x="{larghezza - 10}" y="{yb + 16}" font-size="10.5" text-anchor="end" fill="#7d929c">ai nodi: bootstrap MP/ML (%) · in grassetto ≥ 70</text>')
    out.append("</svg>")
    return "".join(out)


def svg_procrustes(m: dict, titoli: dict, larghezza: int = 560) -> str:
    docs = m.get("documenti", {})
    cons = m.get("consenso") or []
    usati = m.get("usati") or []
    pts = [p for d in docs.values() for p in d["configurazione"]] + cons
    if not pts:
        return ""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    lo, hi = (min(xs), min(ys)), (max(xs), max(ys))
    H = 420
    sc = min((larghezza - 60) / (hi[0] - lo[0] or 1), (H - 60) / (hi[1] - lo[1] or 1))
    X = lambda x: 30 + (x - lo[0]) * sc
    Y = lambda v: H - 30 - (v - lo[1]) * sc
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larghezza} {H}" font-family="IBM Plex Mono,Menlo,monospace"><rect width="{larghezza}" height="{H}" fill="#0b1115"/>']
    for i, k in enumerate(usati):
        c = f"hsl({(i * 137.5) % 360},62%,{52 + (i % 3) * 8}%)"
        for d in docs.values():
            x, v = d["configurazione"][i]
            out.append(f'<circle cx="{X(x):.1f}" cy="{Y(v):.1f}" r="2" fill="{c}" fill-opacity="0.45"/>')
    path = "M" + " L".join(f"{X(x):.1f},{Y(v):.1f}" for x, v in cons)
    out.append(f'<path d="{path}" fill="none" stroke="#ffffff" stroke-opacity="0.6" stroke-width="1"/>')
    for i, (x, v) in enumerate(cons):
        out.append(f'<circle cx="{X(x):.1f}" cy="{Y(v):.1f}" r="4" fill="none" stroke="#fff" stroke-width="1.4"/>'
                   f'<text x="{X(x) + 6:.1f}" y="{Y(v) - 5:.1f}" font-size="9" fill="#9fb3bb">{i + 1}</text>')
    out.append(f'<text x="10" y="{H - 8}" font-size="10" fill="#7d929c">posizione nel testo →</text><text x="10" y="16" font-size="10" fill="#7d929c">↑ estensione (log, pesata)</text></svg>')
    return "".join(out)


def _tps(sorg, dest):
    import numpy as np
    from .scheletro import griglia_tps
    return griglia_tps(np.array(sorg), np.array(dest), n=12, amplifica=1.0)


def svg_tps(cons, conf, mancanti_idx, titolo, larghezza=380) -> str:
    import numpy as np
    g = _tps(cons, conf)
    pts = [p for L in g["linee"] for p in L] + cons + conf
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    lo, hi = (min(xs), min(ys)), (max(xs), max(ys))
    H = 330
    sc = min((larghezza - 20) / (hi[0] - lo[0] or 1), (H - 40) / (hi[1] - lo[1] or 1))
    X = lambda x: 10 + (x - lo[0]) * sc
    Y = lambda v: H - 12 - (v - lo[1]) * sc
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larghezza} {H}" font-family="IBM Plex Mono,Menlo,monospace"><rect width="{larghezza}" height="{H}" fill="#0b1115"/>'
           f'<text x="8" y="14" font-size="11" fill="#d9e4e8">{html.escape(titolo[:46])}</text>']
    for L in g["linee"]:
        out.append('<path d="M' + " L".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in L) + '" fill="none" stroke="#2f5562" stroke-width="0.8"/>')
    for i, ((a, b), (c, d)) in enumerate(zip(cons, conf)):
        col = f"hsl({(i * 137.5) % 360},62%,{52 + (i % 3) * 8}%)"
        out.append(f'<path d="M{X(a):.1f},{Y(b):.1f} L{X(c):.1f},{Y(d):.1f}" stroke="{col}" stroke-width="1.2"/>')
        if i in mancanti_idx:
            out.append(f'<circle cx="{X(c):.1f}" cy="{Y(d):.1f}" r="4.5" fill="none" stroke="{col}" stroke-dasharray="2 2"/>')
        else:
            out.append(f'<circle cx="{X(c):.1f}" cy="{Y(d):.1f}" r="3.2" fill="{col}"/>')
    out.append(f'<text x="{larghezza - 8}" y="{H - 2}" font-size="9.5" text-anchor="end" fill="#7d929c">energia di flessione {g["energia"]:.2f}</text></svg>')
    return "".join(out)


def svg_pca(m: dict, gruppi: list[dict], larghezza=560) -> str:
    docs = {k: d for k, d in m.get("documenti", {}).items() if d.get("punteggi")}
    if len(docs) < 3:
        return ""
    colore = {}
    for i, g in enumerate(gruppi):
        for x in g["membri"]:
            colore[x] = PALETTE[i % len(PALETTE)]
    xs = [d["punteggi"][0] for d in docs.values()]
    ys = [d["punteggi"][1] for d in docs.values()]
    H, mg = 400, 36
    ex = lambda a: (min(a) - (max(a) - min(a)) * 0.08, max(a) + (max(a) - min(a)) * 0.08)
    (x0, x1), (y0, y1) = ex(xs), ex(ys)
    X = lambda v: mg + (v - x0) / (x1 - x0 or 1) * (larghezza - 2 * mg)
    Y = lambda v: H - mg - (v - y0) / (y1 - y0 or 1) * (H - 2 * mg)
    var = m.get("pca", {}).get("varianza", [0, 0])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larghezza} {H}" font-family="IBM Plex Mono,Menlo,monospace"><rect width="{larghezza}" height="{H}" fill="#0b1115"/>',
           f'<path d="M{X(0):.1f},{mg - 10} V{H - mg} M{mg},{Y(0):.1f} H{larghezza - mg}" stroke="#22323a"/>',
           f'<text x="{larghezza - mg}" y="{H - 10}" font-size="11" text-anchor="end" fill="#7d929c">PC1 · {var[0] * 100:.1f}%</text>',
           f'<text x="10" y="{mg - 16}" font-size="11" fill="#7d929c">PC2 · {var[1] * 100:.1f}%</text>']
    for k, d in docs.items():
        c = colore.get(k, "#8aa1aa")
        out.append(f'<circle cx="{X(d["punteggi"][0]):.1f}" cy="{Y(d["punteggi"][1]):.1f}" r="{6 if d.get("anomala") else 4.5}" fill="{c}" fill-opacity="0.85" stroke="{"#ff5d52" if d.get("anomala") else "#0b1115"}" stroke-width="1.5"><title>{html.escape(k)}</title></circle>')
    out.append("</svg>")
    return "".join(out)


def disposizione_rete(rete: dict, iterazioni: int = 600, seme: int = 1):
    """Disposizione a molle (Fruchterman–Reingold con lunghezze proporzionali ai passi)."""
    import numpy as np
    n = rete["nodi"]
    rng = np.random.default_rng(seme)
    P = rng.normal(0, 1, (n, 2)) * 100
    A = np.array([[a, b] for a, b, _ in rete["archi"]], int).reshape(-1, 2)
    d = np.array([x for _, _, x in rete["archi"]], float)
    L = 14 + 90 * np.sqrt(d / (d.max() if len(d) else 1))
    for k in range(iterazioni):
        T = max(0.02, 1 - k / iterazioni)
        diff = P[:, None, :] - P[None, :, :]
        d2 = (diff ** 2).sum(-1) + 0.01
        F = (diff * (420 / d2)[:, :, None]).sum(1)
        if len(A):
            v = P[A[:, 1]] - P[A[:, 0]]
            ln = np.sqrt((v ** 2).sum(1)) + 1e-6
            f = ((ln - L) * 0.06)[:, None] * v / ln[:, None]
            np.add.at(F, A[:, 0], f)
            np.add.at(F, A[:, 1], -f)
        F -= P * 0.002
        P += np.clip(F * T, -8, 8)
    return P


def svg_rete(rete: dict, otu: dict, larghezza=760, altezza=600) -> str:
    import math
    P = disposizione_rete(rete)
    x0, y0 = P.min(0)
    x1, y1 = P.max(0)
    sc = min((larghezza - 120) / ((x1 - x0) or 1), (altezza - 40) / ((y1 - y0) or 1))
    X = lambda v: 20 + (v - x0) * sc
    Y = lambda v: 20 + (v - y0) * sc
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larghezza} {altezza}" font-family="IBM Plex Mono,Menlo,monospace"><rect width="{larghezza}" height="{altezza}" fill="#0b1115"/>']
    for a, b, d in rete["archi"]:
        out.append(f'<line x1="{X(P[a,0]):.1f}" y1="{Y(P[a,1]):.1f}" x2="{X(P[b,0]):.1f}" y2="{Y(P[b,1]):.1f}" stroke="#4a6068" stroke-width="1.2"><title>{d:g} caratteri</title></line>')
    for i in range(rete["nodi"]):
        x, y = X(P[i, 0]), Y(P[i, 1])
        if i >= rete["osservati"]:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="#5d717a"/>')
            continue
        m = rete["membri"][i]
        r = 5 + 2.2 * math.sqrt(len(m))
        cats = {}
        for t in m:
            c = otu.get(t, {}).get("colore", "#8aa1aa")
            cats[c] = cats.get(c, 0) + 1
        a0 = 0.0
        for c, k in cats.items():
            if k == len(m):
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{c}" stroke="#0b1115"/>')
                break
            a1 = a0 + k / len(m) * 2 * math.pi
            out.append(f'<path d="M{x:.1f},{y:.1f} L{x + r * math.cos(a0):.1f},{y + r * math.sin(a0):.1f} A{r:.1f},{r:.1f} 0 {1 if a1 - a0 > math.pi else 0} 1 {x + r * math.cos(a1):.1f},{y + r * math.sin(a1):.1f}Z" fill="{c}"/>')
            a0 = a1
        lab = " ".join(otu.get(t, {}).get("codice", t) for t in m)
        out.append(f'<text x="{x + r + 3:.1f}" y="{y + 3:.1f}" font-size="9" fill="#c9d7dc"><title>{html.escape(", ".join(m))}</title>{html.escape(lab)}</text>')
    out.append("</svg>")
    return "".join(out)


def svg_ld(ld: dict, lato: int = 520, max_celle: int = 120) -> str:
    import numpy as np
    R = np.array(ld["r2"])
    n = len(R)
    if n == 0:
        return ""
    if n > max_celle:                       # media a blocchi per tenere leggero l'SVG
        k = int(np.ceil(n / max_celle))
        m = n // k * k
        R = R[:m, :m].reshape(m // k, k, m // k, k).mean((1, 3))
        n = len(R)
    px = lato / n
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {lato} {lato}" shape-rendering="crispEdges">']
    for i in range(n):
        for j in range(n):
            v = 1.0 if i == j else float(R[i, j])
            out.append(f'<rect x="{j * px:.2f}" y="{i * px:.2f}" width="{px + 0.3:.2f}" height="{px + 0.3:.2f}" fill="hsl({190 - v * 190:.0f},80%,{8 + v * 55:.0f}%)"/>')
    out.append("</svg>")
    return "".join(out)


def sezione_popolazione(pop: dict, otu: dict) -> str:
    """Il documento in esame rispetto al corpus, in prosa e in tabella."""
    def cod(k):
        return otu.get(k, {}).get("codice", k)

    def sup(s):
        return f"{s[0]:.0f}/{s[1]:.0f}" if s else "—"
    if not pop.get("incluso"):
        return f"<h2>Il documento nella sua popolazione</h2><p class='nota'>{html.escape(pop.get('motivo', ''))}</p>"
    f = pop.get("forma") or {}
    z = pop.get("sezioni") or {}
    par = pop.get("parenti") or []
    vic = pop.get("vicini") or []
    forma = f"distanza di Procrustes dal consenso {f['distanza']}" if f.get("distanza") is not None else (f.get("nota") or "")
    if f.get("percentile") is not None:
        forma += f", più lontano del {f['percentile']:.0f}% del corpus"
    if f.get("anomala"):
        forma += "; forma anomala"
    presenti, mancanti = z.get("presenti", []), z.get("mancanti", [])
    parente = ", ".join(cod(x) for x in par[0]["documenti"]) if par else "—"
    righe = []
    for x in vic:
        q = "" if x.get("quota_testo") is None else f"{x['quota_testo'] * 100:.1f}% / {x['quota_altro'] * 100:.1f}%"
        righe.append(f"<tr><td>{html.escape(cod(x['id']))}</td><td>{x['somiglianza'] * 100:.0f}%</td><td>{q}</td>"
                     f"<td style='font-size:12px'>{html.escape((x.get('estratto') or '')[:200])}</td></tr>")
    return ("<h2>Il documento nella sua popolazione</h2>"
            f"<p>Documento in esame: <b>{html.escape(cod(pop['id']))}</b> ({html.escape(pop['id'])}). {html.escape(forma)}. "
            f"Sezioni del modello {html.escape(z.get('modello', ''))} riconosciute: {len(presenti)} su {len(presenti) + len(mancanti)}; "
            f"non riconosciute: {html.escape(', '.join(mancanti) or 'nessuna')}. Parente più stretto nell'albero: "
            f"{html.escape(parente)} (sostegno MP/ML {sup(par[0]['supporto']) if par else '—'}); gruppo: {pop.get('gruppo') or 'nessuno'}.</p>"
            "<table><tr><th>Documento vicino</th><th>Blocchi condivisi</th><th>Testo in comune (esame / altro)</th><th>Brano più lungo</th></tr>"
            + "".join(righe) + "</table>")


def svg_confronto(cf: dict, otu: dict, colori: dict, larghezza=1000, altezza=420) -> str:
    """Documenti come colonne (sezioni colorate per omologo) e nastri per i tratti di testo in comune."""
    docs = cf["documenti"]
    n = len(docs)
    top, bot, cw, m = 40, 12, 22, 60
    gap = (larghezza - 2 * m - cw) / max(n - 1, 1)
    hh = altezza - top - bot
    X = lambda i: m + i * gap
    Y = lambda f: top + f * hh
    col = {"in sede": ("#4fd1e0", .26), "spostato": ("#ffb547", .6), "fuori modello": ("#8aa1aa", .22)}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larghezza} {altezza}" font-family="IBM Plex Mono,Menlo,monospace"><rect width="{larghezza}" height="{altezza}" fill="#0b1115"/>']
    for p, c in enumerate(cf["coppie"]):
        x0, x1 = X(p) + cw, X(p + 1)
        xm = (x0 + x1) / 2
        for t in c["tratti"]:
            a0, b0 = Y(t["a"][0]), Y(t["b"][0])
            a1, b1 = max(Y(t["a"][1]), a0 + .7), max(Y(t["b"][1]), b0 + .7)
            k, o = col[t["stato"]]
            out.append(f'<path d="M{x0:.1f},{a0:.1f}C{xm:.1f},{a0:.1f} {xm:.1f},{b0:.1f} {x1:.1f},{b0:.1f}L{x1:.1f},{b1:.1f}C{xm:.1f},{b1:.1f} {xm:.1f},{a1:.1f} {x0:.1f},{a1:.1f}Z" fill="{k}" fill-opacity="{o}"/>')
    for i, d in enumerate(docs):
        out.append(f'<rect x="{X(i):.1f}" y="{top}" width="{cw}" height="{hh}" fill="#16232a" rx="3"/>')
        for z in d["sezioni"]:
            out.append(f'<rect x="{X(i):.1f}" y="{Y(z["a"]):.1f}" width="{cw}" height="{max(1, (z["b"] - z["a"]) * hh):.1f}" fill="{colori.get(z["omologo"], "#33434b")}"><title>{html.escape(z["titolo"])}</title></rect>')
        o = otu.get(d["id"], {})
        out.append(f'<text x="{X(i) + cw / 2:.1f}" y="{top - 20}" text-anchor="middle" font-size="12" font-weight="700" fill="{o.get("colore", "#d9e4e8")}"><title>{html.escape(d["id"])}</title>{html.escape(o.get("codice", d["id"][:16]))}</text>')
        out.append(f'<text x="{X(i) + cw / 2:.1f}" y="{top - 7}" text-anchor="middle" font-size="9.5" fill="#7d929c">{d["parole"] / 1000:.1f}k parole</text>')
    out.append("</svg>")
    return "".join(out)


_CSS = """:root{--bg:#0a0f13;--pan:#10181e;--line:#1f2c34;--ink:#d9e4e8;--mute:#7d929c;--acc:#4fd1e0}*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 "IBM Plex Sans",system-ui,sans-serif}main{max-width:1180px;margin:0 auto;padding:22px 26px 60px}
h1{font-size:22px;margin:0 0 4px}h1 b{color:var(--acc)}h2{font:600 12px/1 ui-monospace,Menlo,monospace;letter-spacing:.09em;text-transform:uppercase;color:var(--mute);margin:30px 0 10px}
.sub{color:var(--mute);font:12px ui-monospace,Menlo,monospace}.kpi{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}.kpi div{border:1px solid var(--line);border-radius:8px;padding:7px 11px;background:var(--pan)}
.kpi b{display:block;font:600 19px/1.1 ui-monospace,Menlo,monospace}.kpi span{font-size:11.5px;color:var(--mute)}svg{width:100%;height:auto;display:block;border-radius:8px}
table{width:100%;border-collapse:collapse;font-size:12.5px}td,th{padding:5px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{color:var(--mute);font:600 11px ui-monospace,Menlo,monospace}
.griglia{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:10px}.due{display:grid;grid-template-columns:1fr 1fr;gap:12px}p{max-width:900px}.nota{color:var(--mute);font-size:12.5px}
a{color:var(--acc)}code{font-size:12.5px}@media(max-width:800px){.due{grid-template-columns:1fr}}"""


def report(es: dict) -> str:
    rif = es["riferimento"]
    esterni = {t for t in es["matrice"]["taxa"] if t.startswith("[")}
    metodo = "ML" if es.get("ml") else "MP"
    unita = "cambiamenti attesi per carattere" if es.get("ml") else "passi"
    cfg = es["cfg"]
    otu = es.get("otu") or {}
    alb = svg_albero(rif, es["supporti"], es["gruppi"], esterni, titolo=f"Albero {metodo} migliore, radicato su {es['matrice']['esterno']}", unita=unita, otu=otu)
    m = es.get("morfometria") or {}
    tit = es.get("titoli_modello", {})
    parti = [f"<!DOCTYPE html><html lang='it'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>BISSO · report del laboratorio</title><style>{_CSS}</style></head><body><main>",
             f"<h1><b>BISSO</b> · scheletro e filogenesi delle copie</h1><div class='sub'>{html.escape(cfg.get('cartella', ''))} · BISSO {es['versione']} · {es['data']} · {es['durata_s']} s</div>"]
    mp, ml = es.get("mp") or {}, es.get("ml") or {}
    kpi = [(len(es["matrice"]["taxa"]) - len(esterni), "documenti"), (f"{es['matrice']['caratteri']:.0f}", "caratteri"),
           (es["matrice"]["pattern"], "pattern"), (es["repliche"], "repliche bootstrap")]
    if mp:
        kpi += [(f"{mp['lunghezza']:.0f}", "lunghezza MP"), (mp["ci"], "CI"), (mp["ri"], "RI")]
    if ml:
        kpi += [(ml["lnL"], "lnL ML")]
    kpi += [(len(es["gruppi"]), "gruppi (ML ≥ 70)")]
    parti.append("<div class='kpi'>" + "".join(f"<div><b>{v}</b><span>{t}</span></div>" for v, t in kpi) + "</div>")
    parti.append("<h2>Cladogramma</h2>" + alb)
    if es["gruppi"]:
        parti.append("<table><tr><th>Gruppo</th><th>Bootstrap MP/ML</th><th>Documenti</th></tr>" + "".join(
            f"<tr><td style='color:{PALETTE[i % len(PALETTE)]};font-weight:700'>{g['nome']}</td><td>{g['mp']:.0f}/{g['ml']:.0f}</td><td>{html.escape(', '.join(g['membri']))}</td></tr>"
            for i, g in enumerate(es["gruppi"])) + "</table>")
    if otu:
        cats = {}
        for t, o in otu.items():
            cats.setdefault(o["categoria"], o["colore"])
        parti.append("<div style='margin:8px 0'>" + "".join(f"<span style='display:inline-block;margin:0 12px 4px 0;font:12px ui-monospace,Menlo,monospace'><i style='display:inline-block;width:10px;height:10px;border-radius:2px;background:{c};margin-right:5px'></i>{html.escape(k)}</span>" for k, c in sorted(cats.items())) + "</div>")
        grp = {x: g["nome"] for g in es["gruppi"] for x in g["membri"]}
        parti.append("<h2>Foglie: codici</h2><table><tr><th>Codice</th><th>Categoria</th><th>Anno</th><th>Modello</th><th>Gruppo</th><th>Documento</th></tr>" + "".join(
            f"<tr><td style='color:{o['colore']};font-weight:700;font-family:ui-monospace,Menlo,monospace'>{html.escape(o['codice'])}</td><td>{html.escape(o['categoria'])}</td><td>{html.escape(o.get('anno') or '')}</td>"
            f"<td>{html.escape(o.get('modello') or '')}</td><td>{grp.get(t, '')}</td><td style='font-family:ui-monospace,Menlo,monospace;font-size:11.5px'>{html.escape(t)}</td></tr>"
            for t, o in sorted(otu.items(), key=lambda x: x[1]["codice"])) + "</table>")
    sel = es.get("selezione")
    if sel and sel.get("profilo"):
        from .selezione import svg_profilo, tabella
        parti.append("<h2>Selezione sulle clausole (dN/dS)</h2>" + svg_profilo(sel["profilo"]) +
                     f"<p class='nota'>Siti conservati: contesti di parole che almeno l'80% dei documenti completa con lo stesso valore "
                     f"({sel['siti_conservati']} siti). Per ogni documento e sezione: quanti obblighi (soglie, termini, negazioni, «deve/può», "
                     f"«almeno/massimo») differiscono dal valore della famiglia, contro quanti se ne attendono dal tasso della famiglia e da quanto "
                     f"il documento riscrive la sezione. Segnalati: q &lt; 0,05 dopo Benjamini–Hochberg su {sel['righe']} confronti "
                     f"({sel['segnalate']} segnalati). La classifica serve a scegliere cosa leggere: uno scostamento può essere legittimo.</p>"
                     + tabella(sel["classifica"], lambda k: otu.get(k, {}).get("codice", k)))
    pop = es.get("popolazione")
    if pop:
        parti.append(sezione_popolazione(pop, otu))
    cf = es.get("confronto")
    if cf and cf.get("coppie"):
        chiavi = sorted({z["omologo"] for d in cf["documenti"] for z in d["sezioni"] if z["omologo"]})
        ordine = es.get("chiavi") or chiavi
        colori = {k: f"hsl({(i * 137.5) % 360:.0f},62%,{52 + (i % 3) * 8}%)" for i, k in enumerate(ordine)}
        righe = "".join(f"<tr><td>{html.escape(otu.get(c['da'], {}).get('codice', c['da']))} → {html.escape(otu.get(c['a'], {}).get('codice', c['a']))}</td>"
                        f"<td>{c['quota_da'] * 100:.1f}% / {c['quota_a'] * 100:.1f}%</td><td>{c['stati']['in sede'] * 100:.0f}%</td><td>{c['stati']['spostato'] * 100:.0f}%</td>"
                        f"<td>{c['stati']['fuori modello'] * 100:.0f}%</td><td>{len(c['tratti'])}</td></tr>" for c in cf["coppie"])
        estr = sorted(((c, t) for c in cf["coppie"] for t in c["tratti"] if t.get("estratto")), key=lambda x: -x[1]["parole"])[:6]
        parti.append("<h2>Confronto fra testi</h2>" + svg_confronto(cf, otu, colori) +
                     "<p class='nota'>Colonne: i documenti più legati dai blocchi copiati, con le sezioni colorate per sezione del modello. Nastri: tratti identici di almeno "
                     f"{cf['n']} parole; azzurro = nella stessa sezione omologa, arancio = spostati in un'altra sezione, grigio = fuori dalle sezioni del modello.</p>"
                     "<table><tr><th>Coppia</th><th>Testo in comune (primo / secondo)</th><th>In sede</th><th>Spostato</th><th>Fuori modello</th><th>Tratti</th></tr>" + righe + "</table>" +
                     "".join(f"<p class='nota'><b>{t['parole']} parole, {t['stato']}</b>: «{html.escape(t['estratto'])}…»</p>" for c, t in estr))
    rt = es.get("rete")
    if rt:
        parti.append(f"<h2>Median-joining network</h2>{svg_rete(rt, otu)}<p class='nota'>{rt['osservati']} nodi osservati, {rt['mediani']} vettori mediani (punti scuri: documenti intermedi "
                     f"non osservati), {len(rt['archi'])} collegamenti, lunghezza totale {rt['lunghezza']:g} passi, ε = {rt.get('eps', 0)}"
                     f"{'; costruzione interrotta perché la rete diventava troppo reticolata' if rt.get('interrotta') else ''}.</p>")
    ldr = es.get("ld")
    if ldr:
        dec = ldr.get("decadimento") or []
        parti.append("<h2>Linkage disequilibrium fra i blocchi copiati</h2><div class='due'><div>" + svg_ld(ldr) + "</div><div><table><tr><th>Distanza (parole)</th><th>r² medio</th><th>Incompatibili</th><th>Coppie</th></tr>" +
                     "".join(f"<tr><td>{d['da']}–{d['a']}</td><td>{d['r2']:.3f}</td><td>{d['incompatibili'] * 100:.0f}%</td><td>{d['coppie']}</td></tr>" for d in dec) +
                     f"</table><p class='nota'>{len(ldr['caratteri'])} blocchi più informativi; r² medio {ldr['r2_medio']:.3f}, D' medio {ldr['dprime_medio']:.3f}; coppie incompatibili con un solo albero "
                     f"(tutte e quattro le combinazioni presenti): {ldr['incompatibili'] * 100:.1f}%. Una quota alta indica copia da più fonti, l'equivalente della ricombinazione.</p></div></div>")
    if m.get("documenti"):
        parti.append("<h2>Morfometria dello scheletro</h2><div class='due'>" + svg_procrustes(m, tit) + svg_pca(m, es["gruppi"]) + "</div>")
        usati = m.get("usati", [])
        parti.append("<p class='nota'>A sinistra: configurazioni allineate con Procrustes (punti colorati per sezione) e consenso (cerchi bianchi numerati: " +
                     "; ".join(f"{i + 1} {html.escape(tit.get(k, k))}" for i, k in enumerate(usati)) + "). A destra: morfospazio (PC1 × PC2), colori dei gruppi del cladogramma.</p>")
        docs = m["documenti"]
        scelti = sorted(docs, key=lambda k: -(docs[k].get("distanza") or 0))[:6]
        parti.append("<h2>Griglie di deformazione (TPS) delle sei forme più lontane dal consenso</h2><div class='griglia'>" + "".join(
            svg_tps(m["consenso"], docs[k]["configurazione"], {usati.index(x) for x in docs[k].get("mancanti") or [] if x in usati},
                    f"{k} · d = {docs[k]['distanza']:.3f}") for k in scelti) + "</div>")
        a = m.get("allometria") or {}
        parti.append(f"<p class='nota'>Allometria: log(lunghezza) spiega il {a.get('r2_pc1', 0) * 100:.0f}% della PC1 e il {a.get('r2_distanza', 0) * 100:.0f}% della distanza dal consenso.</p>")
    fam = es["matrice"]["famiglie"]
    parti.append("<h2>Materiali e metodi</h2>" + f"""<p>Documenti letti dalla cartella indicata; {len(es['matrice']['esclusi'])} esclusi perché con troppo pochi titoli di sezione riconoscibili
({html.escape(', '.join(es['matrice']['esclusi'][:20]))}). Matrice di caratteri binari: {fam.get('blocco', 0)} blocchi di testo condivisi (8-grammi contigui con lo stesso
insieme di documenti fusi in un carattere), {fam.get('sezione', 0)} presenze di sezione, {fam.get('ordine', 0)} caratteri d'ordine, {fam.get('difetto', 0)} difetti di
struttura. I modelli ufficiali entrano come taxa esterni (? per i blocchi); radice su {html.escape(es['matrice']['esterno'])}.</p>
<p>Massima parsimonia: Fitch, pesi uguali, partenze da neighbor joining e da addizione casuale ({cfg.get('partenze', 5)}), scambi NNI. Massima verosimiglianza: Mk a due stati
con correzione Mkv (Lewis 2001), lunghezze dei rami ottimizzate, scambi NNI a partire dall'albero MP. Bootstrap non parametrico: {es['repliche']} repliche (seme {cfg.get('seme', 1)}),
ricerca MP e ML ripetuta in ogni replica; i valori ai nodi sono le percentuali di repliche MP/ML che contengono il clade. Gruppi: cladi non annidati con bootstrap ML ≥ 70,
da 3 documenti a metà del gruppo interno. Implementazione in numpy, verificata contro enumerazione esaustiva (Fitch e verosimiglianza) e su dati simulati.</p>
<p>Foglie: codice uniforme categoria+anno (ENTE-AA quando c'è un documento per anno) o categoria+progressivo; colore per categoria, nome completo nella tabella
e al passaggio del mouse. Median-joining network (Bandelt, Forster e Röhl 1999): rete di minima estensione unione di tutti gli alberi minimi (ε = parametro di rilassamento),
poi vettori mediani aggiunti per ogni terna di nodi collegati quando accorciano la rete, e potati quelli con meno di tre collegamenti; i vettori mediani sono documenti
intermedi non osservati (una bozza o un modello locale perduto). Linkage disequilibrium fra i blocchi copiati più informativi: r², D' e test dei quattro gameti
(Hudson e Kaplan 1985), decadimento dell'r² con la distanza in parole dentro lo stesso documento di riferimento.</p>
<p>File: <a href="matrice.nex">matrice.nex</a> (da analizzare con PAUP*, TNT, IQ-TREE <code>-m MK+ASC</code>), <a href="albero_ml.nwk">albero_ml.nwk</a>, <a href="albero_mp.nwk">albero_mp.nwk</a>,
<a href="risultati.json">risultati.json</a>.</p>""")
    parti.append("<h2>Limiti</h2><p class='nota'>La copia fra documenti non è sempre ad albero: un testo può derivare da due fonti, e l'albero allora è un compromesso (lo dicono CI e RI bassi). "
                 "Il bootstrap misura la stabilità rispetto ai caratteri, non la verità storica. I blocchi dipendono dall'estrazione del testo dai PDF.</p>")
    parti.append("</main></body></html>")
    return "".join(parti)
