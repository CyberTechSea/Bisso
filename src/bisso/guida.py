"""La guida del laboratorio servita dall'interfaccia (/guida): il file guida.md reso in HTML, senza dipendenze.

guida.md è la stessa guida di docs/laboratorio.md (un test controlla che coincidano)."""
from __future__ import annotations

import html
import re
from pathlib import Path

FILE = Path(__file__).parent / "guida.md"


def _inline(t: str) -> str:
    codici: list[str] = []

    def tieni(m):
        codici.append(m.group(1))
        return f"\x00{len(codici) - 1}\x00"
    t = re.sub(r"`([^`]+)`", tieni, t)          # il codice non si tocca: * e _ dentro restano letterali
    t = html.escape(t, quote=False)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![*\w])\*([^*]+)\*(?!\w)", r"<i>\1</i>", t)
    t = re.sub(r"!\[([^\]]*)\]\(img/([^)]+)\)", r'<img alt="\1" src="/guida/img/\2">', t)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
    return re.sub(r"\x00(\d+)\x00", lambda m: "<code>" + html.escape(codici[int(m.group(1))].replace("\\|", "|"), quote=False) + "</code>", t)


def md_html(md: str) -> str:
    out, para, lista, tab, codice = [], [], None, [], None
    def chiudi():
        nonlocal para, lista, tab
        if para:
            out.append("<p>" + _inline(" ".join(para)) + "</p>")
            para = []
        if lista:
            out.append(f"<{lista[0]}>" + "".join(f"<li>{_inline(x)}</li>" for x in lista[1]) + f"</{lista[0]}>")
            lista = None
        if tab:
            righe = [[c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))]
                     for r in tab if not re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", r)]
            out.append("<table>" + "".join("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{_inline(c)}</{'th' if i == 0 else 'td'}>" for c in r) + "</tr>"
                                            for i, r in enumerate(righe)) + "</table>")
            tab = []
    for r in md.splitlines():
        if codice is not None:
            if r.startswith("```"):
                out.append("<pre><code>" + html.escape("\n".join(codice)) + "</code></pre>")
                codice = None
            else:
                codice.append(r)
            continue
        if r.startswith("```"):
            chiudi()
            codice = []
            continue
        m = re.match(r"(#{1,4})\s+(.*)", r)
        if m:
            chiudi()
            n = len(m.group(1))
            ident = re.sub(r"[^a-z0-9]+", "-", m.group(2).lower()).strip("-")
            out.append(f'<h{n} id="{ident}">{_inline(m.group(2))}</h{n}>')
            continue
        if r.strip().startswith("|"):
            if para or lista:
                chiudi()
            tab.append(r)
            continue
        m = re.match(r"\s*([-*]|\d+\.)\s+(.*)", r)
        if m and not para:
            tipo = "ol" if m.group(1)[0].isdigit() else "ul"
            if tab:
                chiudi()
            if lista and lista[0] != tipo:
                chiudi()
            lista = lista or (tipo, [])
            lista[1].append(m.group(2))
            continue
        if lista and r.startswith("  ") and r.strip():
            lista[1][-1] += " " + r.strip()
            continue
        if not r.strip():
            chiudi()
            continue
        if lista or tab:
            chiudi()
        para.append(r.strip())
    chiudi()
    return "\n".join(out)


def html_guida() -> str:
    corpo = md_html(FILE.read_text(encoding="utf-8")) if FILE.exists() else "<p>Guida non trovata.</p>"
    return ("<!DOCTYPE html><html lang='it'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>BISSO · guida del laboratorio</title><style>body{margin:0;background:#070c10;color:#d9e4e8;font:15px/1.6 'IBM Plex Sans',system-ui,sans-serif}"
            "main{max-width:900px;margin:0 auto;padding:28px 22px 80px}h1{color:#4fd1e0;font-size:26px}h2{border-top:1px solid #1c2a32;padding-top:18px;margin-top:34px;font-size:20px}"
            "h3{font-size:16px;color:#ffb547;margin-top:24px}code{font:13px 'IBM Plex Mono',Menlo,monospace;background:#0e161c;border:1px solid #1c2a32;border-radius:4px;padding:0 4px}"
            "pre{background:#0e161c;border:1px solid #1c2a32;border-radius:8px;padding:10px 12px;overflow:auto}pre code{border:0;padding:0}"
            "a{color:#4fd1e0}table{border-collapse:collapse;width:100%;font-size:14px;margin:10px 0}td,th{border-bottom:1px solid #1c2a32;padding:5px 7px;text-align:left;vertical-align:top}"
            "th{color:#7d929c;font:600 12px 'IBM Plex Mono',monospace;text-transform:uppercase}img{max-width:100%;border:1px solid #1c2a32;border-radius:8px;margin:8px 0}"
            "li{margin:3px 0}</style></head><body><main>" + corpo + "</main></body></html>")
