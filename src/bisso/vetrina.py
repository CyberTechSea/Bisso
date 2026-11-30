"""Vetrina: una pagina che raccoglie tutti i casi analizzati (gare, codice, progetti) con i loro numeri e i
collegamenti alla regia e al report di ciascuno.

Ogni caso è una cartella con caso.json e la sottocartella esiti/ (prodotta da `bisso analizza`). La categoria si
legge dal campo "categoria" del caso (gare | codice | progetti); il campo "nota" è una riga di presentazione.
I casi riservati compaiono solo nella vetrina generata sulla macchina che li contiene: la pagina non copia testi,
solo numeri, titoli dei rilievi e collegamenti relativi.
"""
from __future__ import annotations

import html
import json
from collections import Counter
import os
from datetime import datetime
from pathlib import Path

CATEGORIE = {"gare": "Gare e appalti", "codice": "Codice sorgente", "progetti": "Progetti e relazioni"}


def _scheda(cartella: Path, radice: Path) -> dict | None:
    caso_p, ris_p = cartella / "caso.json", cartella / "esiti" / "risultati.json"
    if not (caso_p.exists() and ris_p.exists()):
        return None
    caso = json.loads(caso_p.read_text(encoding="utf-8"))
    ris = json.loads(ris_p.read_text(encoding="utf-8"))
    rip = ris.get("riepilogo", {})
    perc = ris.get("percorso_di_revisione", [])
    conf = ris.get("confronti") or {}
    cp = (ris.get("controprova") or {}).get("riepilogo") or {}
    rel = Path(os.path.relpath(cartella / "esiti", radice)).as_posix()   # URL: «/» anche su Windows
    return {
        "categoria": caso.get("categoria", "progetti"), "titolo": caso.get("titolo", cartella.name),
        "nota": caso.get("nota", ""), "riservato": bool(caso.get("riservato")),
        "documenti": len(ris.get("documenti", {})), "rilievi": rip.get("rilievi", len(perc)),
        "verificati": rip.get("verificati", 0), "critici": rip.get("critici", 0),
        "critici_altrove": rip.get("critici_altri_documenti", 0),
        "alta": sum(r.get("certezza") == "alta" for r in perc),
        "controprova": f"{cp.get('confermate', 0)}/{cp.get('citazioni', 0)}" if cp else "—",
        "verificabilita": (f"{conf.get('con_riscontro', 0)}/{conf.get('valori_principale', 0)}"
                           if conf.get("valori_principale") else "—"),
        "primi": [(r.get("gravita", ""), r.get("titolo", "")) for r in perc[:4]],
        "regia": f"{rel}/regia.html", "report": f"{rel}/report.html", "versione": ris.get("bisso", ""),
    }


def costruisci(cartelle: list[Path], out: Path, titolo: str = "BISSO — banco di prova", scheletri: list[Path] | None = None,
               schemi: list[Path] | None = None) -> Path:
    out = Path(out)
    radice = out.parent
    schede = [s for c in cartelle if (s := _scheda(Path(c), radice))]
    tot = {k: sum(s[k] for s in schede) for k in ("documenti", "rilievi", "verificati", "critici")}
    blocchi = []
    for cat, nome in CATEGORIE.items():
        sc = [s for s in schede if s["categoria"] == cat]
        if not sc:
            continue
        carte = []
        for s in sc:
            primi = "".join(f'<li class="g-{html.escape(g)}">{html.escape(t[:150])}</li>' for g, t in s["primi"])
            carte.append(f'''<article class="card">
<div class="h"><span>{html.escape(nome.split()[0].upper())}</span>{'<span class="ris">RISERVATO</span>' if s["riservato"] else ''}<span>BISSO {html.escape(s["versione"])}</span></div>
<h3>{html.escape(s["titolo"])}</h3>{f'<p class="nota">{html.escape(s["nota"])}</p>' if s["nota"] else ''}
<div class="kpis"><div><b>{s["documenti"]}</b><span>documenti</span></div><div><b>{s["rilievi"]}</b><span>rilievi</span></div>
<div><b class="{'ko' if s['critici'] else ''}">{s["critici"]}</b><span>critici nel principale</span></div>
<div><b>{s["controprova"]}</b><span>controprova sugli originali</span></div></div>
<ul class="primi">{primi or '<li class="vuoto">nessun rilievo</li>'}</ul>
<div class="az"><a class="btn acc" href="{html.escape(s["regia"])}">▶ Regia</a><a class="btn" href="{html.escape(s["report"])}">Report</a>
<span class="mini">verificabilità per confronto {s["verificabilita"]} · certezza alta {s["alta"]}</span></div>
</article>''')
        blocchi.append(f'<section><h2>{html.escape(nome)} <span>{len(sc)} casi</span></h2><div class="grid">{"".join(carte)}</div></section>')
    sk_carte = []
    for j in scheletri or []:
        r = json.loads(Path(j).read_text(encoding="utf-8"))
        cart = Path(j).parent.parent if Path(j).parent.name == "esiti" else Path(j).parent
        mp = cart / "caso_struttura.json"
        meta = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
        docs = r.get("documenti", {})
        n_an = sum(1 for d in docs.values() for x in d.get("anomalie", []) if x["tipo"] != "sezione senza omologo")
        anom = [k for k, d in docs.items() if d.get("anomala")]
        v = (r.get("pca") or {}).get("varianza", [0, 0])
        rel = Path(os.path.relpath(Path(j).parent / "morfospazio.html", radice)).as_posix()
        gem = (r.get("filogenesi") or {}).get("gemelli", [])[:3]
        primi = "".join(f'<li>{html.escape(a)} ~ {html.escape(b)} · {s_:.2f}</li>' for a, b, s_, _ in gem)
        sk_carte.append(f'''<article class="card">
<div class="h"><span>STRUTTURA</span><span>morfometria dello scheletro</span></div>
<h3>{html.escape(meta.get("titolo") or cart.name.replace("_", " "))}</h3><p class="nota">{html.escape(meta.get("nota") or "Sezioni omologhe ai bandi tipo ANAC, Procrustes, TPS, filogenesi delle copie.")}</p>
<div class="kpis"><div><b>{len(docs)}</b><span>disciplinari</span></div><div><b>{len(r.get("usati", []))}</b><span>punti omologhi</span></div>
<div><b class="{'ko' if n_an else ''}">{n_an}</b><span>anomalie di struttura</span></div><div><b>{round((v[0] + v[1]) * 100) if len(v) > 1 else 0}%</b><span>varianza PC1+PC2</span></div></div>
<ul class="primi">{primi or '<li class="vuoto">nessuna coppia di copie</li>'}</ul>
<div class="az"><a class="btn acc" href="{html.escape(rel)}">▶ Morfospazio</a><span class="mini">forme anomale: {html.escape(", ".join(anom) or "nessuna")}</span></div>
</article>''')
    sc_carte = []
    for j in schemi or []:
        r = json.loads(Path(j).read_text(encoding="utf-8"))["confronto"]
        n = Counter(x["esito"] for x in r["righe"])
        rel = Path(os.path.relpath(Path(j).parent / "schema.html", radice)).as_posix()
        mancano = [x["titolo"] for x in r["righe"] if x["esito"] in ("assente", "parte assente")][:4]
        sc_carte.append(f'''<article class="card">
<div class="h"><span>SCHEMA</span><span>{html.escape(r["schema"].get("natura") or "")[:60]}</span></div>
<h3>{html.escape(r["documento"])}</h3><p class="nota">{html.escape(r["schema"].get("titolo") or "")}</p>
<div class="kpis"><div><b>{len(r["righe"])}</b><span>elementi attesi</span></div><div><b>{n["titolo"]}</b><span>in un titolo</span></div>
<div><b>{n["solo nel testo"]}</b><span>solo nel testo</span></div><div><b class="{'ko' if n['assente'] + n['parte assente'] else ''}">{n["assente"] + n["parte assente"]}</b><span>assenti</span></div></div>
<ul class="primi">{"".join(f"<li>{html.escape(m)}</li>" for m in mancano) or '<li class="vuoto">nessun elemento assente</li>'}</ul>
<div class="az"><a class="btn acc" href="{html.escape(rel)}">▶ Confronto</a></div>
</article>''')
    if sc_carte:
        blocchi.append(f'<section><h2>Confronto con lo schema <span>{len(sc_carte)} documenti</span></h2><div class="grid">{"".join(sc_carte)}</div></section>')
    if sk_carte:
        blocchi.append(f'<section><h2>Struttura dei documenti <span>{len(sk_carte)} corpora</span></h2><div class="grid">{"".join(sk_carte)}</div></section>')
    pagina = f'''<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titolo)}</title>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{--bg:#0a0f13;--pan:#10181e;--line:#1f2c34;--ink:#d9e4e8;--mute:#7d929c;--acc:#4fd1e0;--ko:#ff5d52;--ok:#6fdc8c;--warn:#ffb547}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 "IBM Plex Sans",system-ui,sans-serif}}
header{{padding:22px 28px;border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:18px;align-items:flex-end;justify-content:space-between}}
h1{{margin:0;font-size:20px}}h1 b{{color:var(--acc)}}.sub{{color:var(--mute);font:12px "IBM Plex Mono",monospace;margin-top:4px}}
.tot{{display:flex;gap:10px}}.tot div{{border:1px solid var(--line);border-radius:8px;padding:8px 12px;background:var(--pan)}}
.tot b{{display:block;font:600 22px/1.1 "IBM Plex Mono",monospace}}.tot span{{font-size:12px;color:var(--mute)}}
main{{padding:8px 28px 40px}}section h2{{font:600 12px/1 "IBM Plex Mono",monospace;letter-spacing:.1em;color:var(--mute);text-transform:uppercase;margin:26px 0 12px;display:flex;gap:10px}}
section h2 span{{color:var(--acc)}}.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:14px}}
.card{{background:var(--pan);border:1px solid var(--line);border-radius:10px;padding:14px 16px;display:flex;flex-direction:column;gap:8px}}
.card .h{{display:flex;gap:8px;font:600 10px/1 "IBM Plex Mono",monospace;color:var(--mute);letter-spacing:.08em}}.card .h .ris{{color:var(--warn)}}
.card h3{{margin:0;font-size:15px;font-weight:600}}.nota{{margin:0;color:var(--mute);font-size:13px}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:6px}}.kpis div{{border:1px solid var(--line);border-radius:7px;padding:6px 8px}}
.kpis b{{display:block;font:600 18px/1.1 "IBM Plex Mono",monospace}}.kpis b.ko{{color:var(--ko)}}.kpis span{{font-size:11px;color:var(--mute)}}
.primi{{margin:0;padding-left:16px;font-size:12.5px}}.primi li{{margin:2px 0}}.primi li.g-alta::marker{{color:var(--ko)}}.primi li.g-media::marker{{color:var(--warn)}}.vuoto{{color:var(--mute)}}
.az{{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:auto}}.btn{{border:1px solid var(--line);border-radius:6px;padding:6px 11px;color:var(--ink);text-decoration:none;font-size:13px}}
.btn.acc{{border-color:var(--acc);color:var(--acc)}}.btn:hover{{background:#16222a}}.mini{{color:var(--mute);font:11px "IBM Plex Mono",monospace}}
footer{{color:var(--mute);font:12px "IBM Plex Mono",monospace;padding:0 28px 30px}}
</style></head><body>
<header><div><h1><b>BISSO</b> · {html.escape(titolo.split("—")[-1].strip())}</h1>
<div class="sub">verificatore visivo di coerenza tra documenti, codice e fonti · generata il {datetime.now():%d/%m/%Y %H:%M}</div></div>
<div class="tot"><div><b>{len(schede)}</b><span>casi</span></div><div><b>{tot["documenti"]}</b><span>documenti</span></div>
<div><b>{tot["rilievi"]}</b><span>rilievi</span></div><div><b>{tot["verificati"]}</b><span>verificati alla lettera</span></div></div></header>
<main>{"".join(blocchi)}</main>
<footer>Ogni rilievo cita il testo alla lettera; la regia ripercorre la traccia reale dell'analisi. Rilievi «da verificare»
sono domande per chi legge, non verdetti. La verificabilità per confronto dice quanti valori del documento principale
hanno un riscontro in un altro documento.</footer></body></html>'''
    out.write_text(pagina, encoding="utf-8")
    return out
