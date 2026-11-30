"""Confronto di un singolo documento con lo schema da cui dovrebbe derivare: `bisso schema`.

Un documento solo non ha un morfospazio, ma ha un modello: il contratto che ne fissa le prestazioni, il piano che
ne elenca le analisi, una norma che ne stabilisce i contenuti minimi, o una buona pratica dichiarata come tale.
Lo schema è un file JSON con gli elementi attesi; per ognuno il modulo dice se il documento lo tratta in un titolo,
solo nel testo (con la citazione e la pagina) o per niente, e da dove viene l'obbligo (con la citazione della fonte,
ritrovata alla lettera nel suo documento).

Inoltre: titoli gerarchici (1, 1.1, 1.1.1) con salti e doppioni di numerazione a ogni livello; corrispondenza
fra le sottosezioni di due parti (Metodi ↔ Risultati) per allineamento; sintenia con la versione precedente
(sezioni aggiunte, tolte, spostate, cresciute).
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import __version__
from .scheletro import _INDICE, _norm, _nw, _parole, _sim


@dataclass
class Titolo:
    numero: str            # «4.1.2» oppure «» per i titoli senza numero (stili di Word)
    livello: int
    testo: str
    inizio: int
    pagina: int
    fine: int = 0

    @property
    def etichetta(self) -> str:
        return f"{self.numero} {self.testo}".strip()


@dataclass
class Documento:
    id: str
    testo: str
    titoli: list[Titolo] = field(default_factory=list)
    anomalie: list[dict] = field(default_factory=list)


_NUM = re.compile(r"^[ \t]{0,8}(\d{1,2}(?:\.\d{1,2}){0,3})\.?[ \t]+(\S.{2,118})$")


def _chiudi(titoli: list[Titolo], n: int) -> None:
    """La fine di un titolo è l'inizio del primo titolo successivo di livello uguale o superiore."""
    for i, t in enumerate(titoli):
        t.fine = next((u.inizio for u in titoli[i + 1:] if u.livello <= t.livello), n)


def _pagina(testo: str, pos: int) -> int:
    return testo.count("\f", 0, pos) + 1


def _maiuscolo(t: str) -> bool:
    lettere = [c for c in t.split("(")[0] if c.isalpha()]
    return len(lettere) >= 4 and sum(c.isupper() for c in lettere) >= 0.75 * len(lettere)


def titoli_da_testo(testo: str) -> list[Titolo]:
    """Titoli numerati a più livelli dal testo di un PDF. Il primo livello deve essere in maiuscolo; i
    sottolivelli devono appartenere alla sezione di primo livello in cui cadono (così le voci di elenco e
    l'indice restano fuori)."""
    testo = unicodedata.normalize("NFC", testo)
    righe = testo.splitlines(keepends=True)
    offs, o = [], 0
    for r in righe:
        offs.append(o)
        o += len(r)
    grezzi = []
    for i, r in enumerate(righe):
        s = r.rstrip("\n").replace("\f", "")
        m = _NUM.match(s)
        if not m or _INDICE.search(s):
            continue
        num, tit = m.group(1), re.sub(r"\s{2,}", " ", m.group(2).strip())
        liv = num.count(".") + 1
        if tit[0].islower() or tit.endswith((";", ",")) or re.search(r"\S {4,}\S", m.group(2)):
            continue
        if liv == 1 and not _maiuscolo(tit):
            continue
        grezzi.append(Titolo(num, liv, tit, offs[i], _pagina(testo, offs[i])))
    # catena di primo livello: la più lunga che parte da 1 e cresce al più di 3
    primi = [t for t in grezzi if t.livello == 1]
    migliore: list[Titolo] = []
    for i, t in enumerate(primi):
        if t.numero != "1":
            continue
        cat = [t]
        for u in primi[i + 1:]:
            a, b = int(cat[-1].numero), int(u.numero)
            if a <= b <= a + 3 and not (a == b and _norm(u.testo) == _norm(cat[-1].testo)):
                if a == b and not _maiuscolo(u.testo):
                    continue
                cat.append(u)
        if len(cat) > len(migliore):
            migliore = cat
    if not migliore:
        return []
    out: list[Titolo] = []
    for k, t in enumerate(migliore):
        out.append(t)
        fine = migliore[k + 1].inizio if k + 1 < len(migliore) else len(testo)
        figli = [u for u in grezzi if u.livello > 1 and t.inizio < u.inizio < fine and u.numero.split(".")[0] == t.numero]
        out += figli
    out.sort(key=lambda x: x.inizio)
    _chiudi(out, len(testo))
    return out


def titoli_da_docx(path: Path) -> tuple[str, list[Titolo]]:
    """Titoli dagli stili di Word (Heading/Titolo N); il numero, se c'è, è letto dal testo."""
    import docx
    d = docx.Document(str(path))
    parti, titoli, pos = [], [], 0
    for p in d.paragraphs:
        t = p.text.strip()
        stile = p.style.name if p.style is not None else ""
        m = re.match(r"(?:Heading|Titolo|Intestazione)\s*(\d)", stile.replace("Titolo", "Titolo "))
        if t and m:
            n = re.match(r"(\d{1,2}(?:\.\d{1,2}){0,3})\.?\s+(.*)", t)
            titoli.append(Titolo(n.group(1) if n else "", int(m.group(1)), n.group(2) if n else t, pos, 1))
        parti.append(p.text)
        pos += len(p.text) + 1
    for tb in d.tables:                                   # le tabelle in coda: i loro numeri contano
        for r in tb.rows:
            parti.append(" | ".join(c.text.strip() for c in r.cells))
    testo = "\n".join(parti)
    if titoli:
        base = min(x.livello for x in titoli)
        for x in titoli:
            x.livello = x.livello - base + 1
    _chiudi(titoli, len(testo))
    return testo, titoli


def leggi(id: str, path: Path) -> Documento:
    path = Path(path)
    if path.suffix.lower() == ".docx":
        testo, titoli = titoli_da_docx(path)
    else:
        if path.suffix.lower() == ".pdf":
            import subprocess
            testo = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(path), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        else:
            testo = path.read_text(encoding="utf-8", errors="replace")
        titoli = titoli_da_testo(testo)
        testo = unicodedata.normalize("NFC", testo)
    doc = Documento(id, testo, titoli)
    doc.anomalie = numerazione(titoli)
    return doc


def numerazione(titoli: list[Titolo]) -> list[dict]:
    """Salti e doppioni a ogni livello, dentro lo stesso genitore."""
    out = []
    gruppi: dict[tuple, list[Titolo]] = {}
    for t in titoli:
        if not t.numero:
            continue
        parti = t.numero.split(".")
        gruppi.setdefault((len(parti), ".".join(parti[:-1])), []).append(t)
    for (liv, padre), ts in gruppi.items():
        nums = [int(t.numero.split(".")[-1]) for t in ts]
        if liv > 1 and nums and nums[0] != 1:
            out.append({"tipo": "salto di numerazione", "titolo": ts[0].etichetta, "pagina": ts[0].pagina,
                        "spiegazione": f"La prima sottosezione di {padre} è la {ts[0].numero}: manca {padre}.1."})
        for a, b, na, nb in zip(ts, ts[1:], nums, nums[1:]):
            if nb > na + 1:
                manca = ", ".join(f"{padre + '.' if padre else ''}{x}" for x in range(na + 1, nb))
                out.append({"tipo": "salto di numerazione", "titolo": b.etichetta, "pagina": b.pagina,
                            "spiegazione": f"Dopo {a.numero} viene {b.numero}: manca {manca}."})
            elif nb == na:
                out.append({"tipo": "numero ripetuto", "titolo": b.etichetta, "pagina": b.pagina,
                            "spiegazione": f"Il numero {b.numero} è usato per «{a.testo}» e per «{b.testo}»."})
    return out


# ---------------------------------------------------------------- schema
def _frase(testo: str, pos: int, lung: int = 180) -> str:
    a = max(testo.rfind("\n", 0, pos), pos - lung // 2)
    b = testo.find("\n", pos)
    b = min(b if b >= 0 else len(testo), pos + lung)
    return re.sub(r"\s+", " ", testo[a:b]).strip()


def _spazi(s: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s).replace("’", "'")).strip().lower()


def _parti(doc: Documento, parti: dict[str, str]) -> dict[str, Titolo]:
    out = {}
    for nome, rx in parti.items():
        for t in doc.titoli:
            if t.livello == 1 and re.search(rx, _norm(t.testo)):
                out[nome] = t
                break
    return out


def _sotto(doc: Documento, padre: Titolo) -> list[Titolo]:
    return [t for t in doc.titoli if padre.inizio < t.inizio < padre.fine and t.livello > padre.livello]


def confronta(doc: Documento, schema: dict, fonti: dict[str, str] | None = None) -> dict:
    fonti = {k: _spazi(v) for k, v in (fonti or {}).items()}
    parti = _parti(doc, schema.get("parti", {}))
    righe = []
    for el in schema["elementi"]:
        rx = re.compile(el["cerca"], re.I)
        dove = el.get("in") or [None]
        esiti = []
        for parte in dove:
            if parte and parte not in parti:
                esiti.append({"parte": parte, "esito": "parte assente"})
                continue
            ambito = _sotto(doc, parti[parte]) if parte else doc.titoli
            a, b = (parti[parte].inizio, parti[parte].fine) if parte else (0, len(doc.testo))
            tit = next((t for t in ambito if rx.search(_norm(t.testo)) or rx.search(t.testo)), None)
            if tit:
                esiti.append({"parte": parte, "esito": "titolo", "dove": tit.etichetta, "pagina": tit.pagina})
                continue
            m = rx.search(doc.testo, a, b)
            if m:
                p0 = m.start() + len(m.group(0)) - len(m.group(0).lstrip())
                esiti.append({"parte": parte, "esito": "solo nel testo", "pagina": _pagina(doc.testo, p0),
                              "citazione": _frase(doc.testo, p0)})
            else:
                esiti.append({"parte": parte, "esito": "assente"})
        f = el.get("fonte", {})
        verificata = None
        if f.get("testo") and f.get("doc") in fonti:
            verificata = _spazi(f["testo"]) in fonti[f["doc"]]
        ordine = {"titolo": 0, "solo nel testo": 1, "assente": 2, "parte assente": 2}
        peggiore = max(esiti, key=lambda e: ordine[e["esito"]])["esito"]
        righe.append({**{k: el.get(k) for k in ("chiave", "titolo", "obbligo", "nota")}, "fonte": f,
                      "fonte_verificata": verificata, "esiti": esiti, "esito": peggiore})
    out = {"schema": {k: schema.get(k) for k in ("titolo", "natura", "avvertenza", "fonti")}, "documento": doc.id,
           "righe": righe, "parti": {k: v.etichetta for k, v in parti.items()},
           "anomalie": doc.anomalie, "titoli": [{"numero": t.numero, "livello": t.livello, "testo": t.testo,
                                                  "pagina": t.pagina, "inizio": round(t.inizio / max(len(doc.testo), 1), 5),
                                                  "fine": round(t.fine / max(len(doc.testo), 1), 5)} for t in doc.titoli]}
    for coppia in schema.get("corrispondenze", []):
        a, b = coppia
        if a in parti and b in parti:
            out.setdefault("corrispondenze", []).append(corrispondenza(doc, parti[a], parti[b], a, b))
    return out


def corrispondenza(doc: Documento, pa: Titolo, pb: Titolo, na: str, nb: str) -> dict:
    """Allinea le sottosezioni dirette di due parti (es. Metodi e Risultati)."""
    A = [t for t in _sotto(doc, pa) if t.livello == pa.livello + 1]
    B = [t for t in _sotto(doc, pb) if t.livello == pb.livello + 1]
    coppie = []
    for i, j in _nw([_parole(t.testo) for t in A], [_parole(t.testo) for t in B]):
        x, y = (A[i] if i is not None else None), (B[j] if j is not None else None)
        if x and y and _sim(_parole(x.testo), _parole(y.testo)) < 0.34:
            coppie.append({na: x.etichetta, nb: None})
            coppie.append({na: None, nb: y.etichetta})
        else:
            coppie.append({na: x.etichetta if x else None, nb: y.etichetta if y else None})
    return {"parti": [na, nb], "coppie": coppie,
            "senza_riscontro": [c for c in coppie if not (c[na] and c[nb])]}


def sintenia(nuovo: Documento, vecchio: Documento) -> dict:
    """Le sezioni di due versioni a confronto: uguali, rinominate, aggiunte, tolte, cresciute o ridotte."""
    A, B = vecchio.titoli, nuovo.titoli
    la, lb = max(len(vecchio.testo), 1), max(len(nuovo.testo), 1)
    out = []
    for i, j in _nw([_parole(t.testo) for t in A], [_parole(t.testo) for t in B], soglia=0.5):
        a, b = (A[i] if i is not None else None), (B[j] if j is not None else None)
        r = {"vecchio": a.etichetta if a else None, "nuovo": b.etichetta if b else None,
             "pos_vecchio": [round(a.inizio / la, 5), round(a.fine / la, 5)] if a else None,
             "pos_nuovo": [round(b.inizio / lb, 5), round(b.fine / lb, 5)] if b else None,
             "livello": (b or a).livello}
        if a and b:
            ca, cb = a.fine - a.inizio, b.fine - b.inizio
            r["variazione"] = round((cb - ca) / max(ca, 1), 3)
            r["stato"] = "uguale" if _norm(a.testo) == _norm(b.testo) and a.numero == b.numero else \
                ("rinumerata" if _norm(a.testo) == _norm(b.testo) else "rinominata")
        else:
            r["stato"] = "aggiunta" if b else "tolta"
        out.append(r)
    # una sezione tolta e una aggiunta con lo stesso numero, una accanto all'altra, sono la stessa sezione rinominata
    unite, i = [], 0
    while i < len(out):
        a = out[i]
        b = out[i + 1] if i + 1 < len(out) else None
        if b and {a["stato"], b["stato"]} == {"tolta", "aggiunta"}:
            v, n = (a, b) if a["stato"] == "tolta" else (b, a)
            if v["vecchio"].split(" ")[0] == n["nuovo"].split(" ")[0]:
                va, vb = v["pos_vecchio"], n["pos_nuovo"]
                unite.append({"vecchio": v["vecchio"], "nuovo": n["nuovo"], "pos_vecchio": va, "pos_nuovo": vb,
                              "livello": n["livello"], "stato": "rinominata",
                              "variazione": round(((vb[1] - vb[0]) * lb - (va[1] - va[0]) * la) / max((va[1] - va[0]) * la, 1), 3)})
                i += 2
                continue
        unite.append(a)
        i += 1
    return {"vecchio": vecchio.id, "nuovo": nuovo.id, "caratteri": [la, lb], "sezioni": unite}


# ---------------------------------------------------------------- pagina
_PAGINA = r"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BISSO · confronto con lo schema</title><style>
:root{--bg:#0a0f13;--pan:#10181e;--line:#1f2c34;--ink:#d9e4e8;--mute:#7d929c;--acc:#4fd1e0;--ko:#ff5d52;--ok:#6fdc8c;--warn:#ffb547;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 "IBM Plex Sans",system-ui,sans-serif}
header{padding:20px 26px;border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:18px;align-items:flex-end;justify-content:space-between}
h1{margin:0;font-size:20px}h1 b{color:var(--acc)}.sub{color:var(--mute);font:12px var(--mono);margin-top:4px;max-width:900px}
.kpi{display:flex;flex-wrap:wrap;gap:8px}.kpi div{border:1px solid var(--line);border-radius:8px;padding:7px 11px;background:var(--pan)}
.kpi b{display:block;font:600 20px/1.1 var(--mono)}.kpi span{font-size:11.5px;color:var(--mute)}
main{padding:14px 26px 40px;display:grid;gap:14px}.pan{background:var(--pan);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
h2{font:600 11.5px/1 var(--mono);letter-spacing:.09em;text-transform:uppercase;color:var(--mute);margin:2px 0 10px}
table{width:100%;border-collapse:collapse;font-size:12.5px}td,th{padding:6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{color:var(--mute);font:600 11px var(--mono)}
.e-titolo{color:var(--ok)}.e-testo{color:var(--warn)}.e-assente{color:var(--ko)}.cit{font:12px var(--mono);color:#a9bcc4}.cit::before{content:"«"}.cit::after{content:"»"}
.tag{font:11px var(--mono);border:1px solid var(--line);border-radius:4px;padding:1px 5px;color:var(--mute);white-space:nowrap}
.avv{border-left:3px solid var(--warn);padding:6px 10px;color:#e6d3b0;font-size:13px;margin:0 0 10px}.nota{color:var(--mute);font-size:12.5px}
svg{display:block;width:100%;height:auto}svg text{font-family:var(--mono);fill:var(--mute)}
#tip{position:fixed;pointer-events:none;background:#0d1519;border:1px solid var(--acc);border-radius:6px;padding:6px 8px;font:12px var(--mono);max-width:380px;display:none;z-index:9}
</style></head><body>
<header><div><h1><b>BISSO</b> · confronto con lo schema</h1><div class="sub" id="sub"></div></div><div class="kpi" id="kpi"></div></header>
<main><div class="pan"><h2>Il documento e lo schema</h2><svg id="striscia"></svg><p class="nota">La barra è il documento dall'inizio alla fine; i blocchi sono le sezioni (alti per il primo livello, bassi per i sottolivelli). Sotto, ogni elemento dello schema nel punto in cui il documento lo tratta: verde in un titolo, arancio solo nel testo; in rosso a destra quelli assenti.</p></div>
<div class="pan"><h2>Elementi dello schema</h2><div id="avv"></div><table id="tab"></table></div>
<div class="pan" id="pcorr"><h2>Corrispondenze fra parti</h2><div id="corr"></div></div>
<div class="pan" id="psin"><h2>Versione precedente</h2><svg id="sin"></svg><table id="tsin"></table></div>
<div class="pan"><h2>Numerazione dei titoli</h2><table id="anom"></table></div></main><div id="tip"></div>
<script>
const R=__DATI__;const $=s=>document.querySelector(s);const NS='http://www.w3.org/2000/svg';
const el=(t,a={},p)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const tip=$('#tip');const mostra=(e,t)=>{tip.innerHTML=t;tip.style.display='block';tip.style.left=Math.min(e.clientX+12,innerWidth-390)+'px';tip.style.top=(e.clientY+12)+'px'};const nascondi=()=>tip.style.display='none';
const C=R.confronto,S=C.schema;$('#sub').innerHTML=`${esc(C.documento)} · schema: ${esc(S.titolo)} · natura: ${esc(S.natura)} · BISSO __VER__ · __DATA__`;
const n=k=>C.righe.filter(r=>r.esito===k).length;
$('#kpi').innerHTML=[[C.righe.length,'elementi attesi'],[n('titolo'),'trattati in un titolo'],[n('solo nel testo'),'solo nel testo'],[n('assente')+n('parte assente'),'assenti'],[C.anomalie.length,'anomalie di numerazione']].map(([v,t],i)=>`<div><b style="color:${['','var(--ok)','var(--warn)','var(--ko)','var(--ko)'][i]}">${v}</b><span>${t}</span></div>`).join('');
if(S.avvertenza)$('#avv').innerHTML=`<p class="avv">${esc(S.avvertenza)}</p>`;
// striscia
(function(){const s=$('#striscia'),W=1100,X0=10,SW=W-200,T=C.titoli;const assenti=C.righe.filter(r=>r.esito==='assente'||r.esito==='parte assente');
 const H=86+Math.max(0,assenti.length-4)*13;s.setAttribute('viewBox',`0 0 ${W} ${H}`);
 T.forEach((t,i)=>{const h=t.livello===1?26:12,y=t.livello===1?8:22;const r=el('rect',{x:X0+t.inizio*SW,y,width:Math.max(1,(t.fine-t.inizio)*SW-1),height:h,rx:2,fill:t.livello===1?`hsl(${(i*47)%360} 35% 32%)`:'#3a5560'},s);
  r.onmousemove=e=>mostra(e,`${esc(t.numero)} ${esc(t.testo)}<br>p. ${t.pagina}`);r.onmouseleave=nascondi});
 const pos=x=>{const tt=T.find(t=>x.dove&&(t.numero+' '+t.testo).trim()===x.dove);return tt?tt.inizio:null};
 C.righe.forEach((r,i)=>r.esiti.forEach(x=>{let p=null;if(x.esito==='titolo')p=pos(x);else if(x.esito==='solo nel testo'&&x.pagina){const tt=T.filter(t=>t.pagina<=x.pagina).pop();p=tt?tt.inizio:0}
  if(p==null)return;const c=el('circle',{cx:X0+p*SW+3,cy:48+(i%4)*8,r:4,fill:x.esito==='titolo'?'var(--ok)':'var(--warn)'},s);
  c.onmousemove=e=>mostra(e,`<b>${esc(r.titolo)}</b><br>${x.esito}${x.dove?': '+esc(x.dove):''} · p. ${x.pagina}`);c.onmouseleave=nascondi}));
 assenti.forEach((r,i)=>{const t=el('text',{x:W-185,y:14+i*13,'font-size':10.5},s);t.textContent='✗ '+r.titolo.slice(0,30);t.style.fill='var(--ko)'})})();
// tabella
const cls={'titolo':'e-titolo','solo nel testo':'e-testo','assente':'e-assente','parte assente':'e-assente'};
$('#tab').innerHTML='<tr><th>Elemento atteso</th><th>Obbligo</th><th>Da dove viene</th><th>Nel documento</th></tr>'+C.righe.map(r=>`<tr><td>${esc(r.titolo)}${r.nota?`<div class="nota">${esc(r.nota)}</div>`:''}</td><td>${r.obbligo?`<span class="tag">${esc(r.obbligo)}</span>`:""}</td>
<td>${esc(r.fonte.doc||'')} ${esc(r.fonte.rif||'')}${r.fonte.testo?`<div class="cit">${esc(r.fonte.testo)}</div>`:''}${r.fonte_verificata===true?'<div class="nota">✓ ritrovata alla lettera nella fonte</div>':r.fonte_verificata===false?'<div class="e-assente">✗ non ritrovata nella fonte</div>':''}</td>
<td>${r.esiti.map(x=>`<div class="${cls[x.esito]}">${x.parte?'<span class="tag">'+esc(x.parte)+'</span> ':''}${x.esito}${x.dove?': '+esc(x.dove):''}${x.pagina?' · p. '+x.pagina:''}</div>${x.citazione?`<div class="cit">${esc(x.citazione)}</div>`:''}`).join('')}</td></tr>`).join('');
// corrispondenze
if(!(C.corrispondenze||[]).length)$('#pcorr').style.display='none';else $('#corr').innerHTML=C.corrispondenze.map(k=>{const[a,b]=k.parti;return `<table><tr><th>${esc(a)}</th><th>${esc(b)}</th></tr>${k.coppie.map(c=>`<tr><td class="${c[a]?'':'e-assente'}">${esc(c[a]||'— nessuna sezione')}</td><td class="${c[b]?'':'e-assente'}">${esc(c[b]||'— nessuna sezione')}</td></tr>`).join('')}</table><p class="nota">${k.senza_riscontro.length?k.senza_riscontro.length+' sottosezioni senza riscontro nell\'altra parte.':'Ogni sottosezione ha il suo riscontro.'}</p>`}).join('');
// sintenia
(function(){const Y=R.sintenia;if(!Y){$('#psin').style.display='none';return}const s=$('#sin'),W=1100,X0=110,SW=W-130;s.setAttribute('viewBox',`0 0 ${W} 150`);
 el('text',{x:4,y:28,'font-size':11},s).textContent=Y.vecchio.slice(0,14);el('text',{x:4,y:128,'font-size':11},s).textContent=Y.nuovo.slice(0,14);
 const col={'uguale':'#3f6f7a','rinumerata':'#6a7fc7','rinominata':'var(--warn)','aggiunta':'var(--ok)','tolta':'var(--ko)'};
 Y.sezioni.forEach(z=>{if(z.livello>1)return;if(z.pos_vecchio&&z.pos_nuovo){const[a,b]=z.pos_vecchio,[c,d]=z.pos_nuovo;const p=el('path',{d:`M${X0+a*SW},36 L${X0+b*SW},36 L${X0+d*SW},112 L${X0+c*SW},112Z`,fill:col[z.stato],'fill-opacity':.35,stroke:col[z.stato],'stroke-width':.6},s);
   p.onmousemove=e=>mostra(e,`${esc(z.nuovo)}<br>${z.stato} · ${z.variazione>0?'+':''}${Math.round(z.variazione*100)}% di testo`);p.onmouseleave=nascondi}
  if(z.pos_vecchio)el('rect',{x:X0+z.pos_vecchio[0]*SW,y:18,width:Math.max(1,(z.pos_vecchio[1]-z.pos_vecchio[0])*SW-1),height:18,fill:z.stato==='tolta'?'var(--ko)':'#2b4049'},s);
  if(z.pos_nuovo)el('rect',{x:X0+z.pos_nuovo[0]*SW,y:112,width:Math.max(1,(z.pos_nuovo[1]-z.pos_nuovo[0])*SW-1),height:18,fill:z.stato==='aggiunta'?'var(--ok)':'#2b4049'},s)});
 const camb=Y.sezioni.filter(z=>z.stato!=='uguale'||Math.abs(z.variazione||0)>=0.15);
 $('#tsin').innerHTML='<tr><th>Prima</th><th>Ora</th><th>Cambiamento</th></tr>'+(camb.length?camb.map(z=>`<tr><td>${esc(z.vecchio||'—')}</td><td>${esc(z.nuovo||'—')}</td><td>${z.stato}${z.variazione!=null?` · testo ${z.variazione>0?'+':''}${Math.round(z.variazione*100)}%`:''}</td></tr>`).join(''):'<tr><td colspan="3" class="nota">Stesse sezioni, nello stesso ordine e con estensione simile.</td></tr>')})();
$('#anom').innerHTML=C.anomalie.length?'<tr><th>Tipo</th><th>Dove</th><th>Spiegazione</th></tr>'+C.anomalie.map(a=>`<tr><td class="e-assente">${esc(a.tipo)}</td><td>${esc(a.titolo)} · p. ${a.pagina}</td><td>${esc(a.spiegazione)}</td></tr>`).join(''):'<tr><td class="nota">Nessun salto né doppione nella numerazione dei titoli.</td></tr>';
</script></body></html>"""


def pagina(confronto: dict, sint: dict | None = None) -> str:
    dati = json.dumps({"confronto": confronto, "sintenia": sint}, ensure_ascii=False, default=float).replace("</", "<\\/")
    return (_PAGINA.replace("__DATI__", dati).replace("__VER__", __version__)
            .replace("__DATA__", f"{datetime.now():%d/%m/%Y %H:%M}"))


def carica_schema(schema_o_modello) -> dict:
    """Uno schema: un file JSON, un dizionario, oppure l'id di un modello della libreria (stesso formato)."""
    from . import libreria
    if isinstance(schema_o_modello, dict):
        return libreria.normalizza(schema_o_modello)
    p = Path(schema_o_modello).expanduser()
    if p.is_file():
        return libreria.normalizza(json.loads(p.read_text(encoding="utf-8")))
    m = libreria.elenco().get(str(schema_o_modello))
    if not m:
        raise FileNotFoundError(f"né un file né un modello della libreria: {schema_o_modello}")
    return m


def esegui(schema_path, documento: Path, fonti: dict[str, Path] | None = None, precedente: Path | None = None,
           out: Path | None = None) -> dict:
    schema = carica_schema(schema_path)
    doc = leggi(Path(documento).stem, documento)
    testi_fonti = {k: leggi(k, p).testo for k, p in (fonti or {}).items()}
    ris = confronta(doc, schema, testi_fonti)
    sint = sintenia(doc, leggi(Path(precedente).stem, precedente)) if precedente else None
    if out:
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "schema.json").write_text(json.dumps({"confronto": ris, "sintenia": sint}, ensure_ascii=False, indent=1), encoding="utf-8")
        (out / "schema.html").write_text(pagina(ris, sint), encoding="utf-8")
    return {"confronto": ris, "sintenia": sint}
