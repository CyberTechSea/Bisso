"""BISSO in una sola applicazione: un server, una pagina d'avvio, due modi di lavorare.

  /            avvio: si indica una cartella o un file e si sceglie (o si fa proporre) il modo
  /fascicolo   un documento principale con allegati e fonti: verifica delle affermazioni, report, regia
  /corpus      molti documenti dello stesso tipo: scheletri, filogenesi delle copie, network, confronto fra testi

I due modi condividono la libreria dei modelli e si passano il lavoro: dal fascicolo, «Collocalo in un corpus»
apre il laboratorio con il documento principale da collocare; dal corpus, un clic su una foglia del cladogramma
apre quel documento come fascicolo.
"""
from __future__ import annotations

import json
import re
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import __version__
from . import gui
from . import lab

_DOC = (".pdf", ".docx", ".txt", ".md")
_ASCOLTO = False


def _titoli_simili(testi: dict[str, str]) -> float:
    """Somiglianza media fra gli insiemi di parole dei titoli di sezione (0 = nulla in comune, 1 = stessi titoli)."""
    from .editor_modelli import _titoli
    from .scheletro import _parole
    insiemi = []
    for t in list(testi.values())[:12]:
        tit = _titoli(t, "numerata")
        insiemi.append(frozenset().union(*[_parole(x) for x in tit]) if tit else frozenset())
    coppie = [(a, b) for i, a in enumerate(insiemi) for b in insiemi[i + 1:] if a and b]
    if not coppie:
        return 0.0
    return sum(len(a & b) / len(a | b) for a, b in coppie) / len(coppie)


def rileva(percorso: str) -> dict:
    """Cosa c'è nel percorso, e quale modo di lavorare conviene. È una proposta: l'utente sceglie comunque."""
    p = Path(percorso).expanduser()
    if not p.exists():
        return {"errore": f"non esiste: {p}"}
    if p.is_file():
        return {"percorso": str(p.resolve()), "modo": "fascicolo", "documenti": 1,
                "motivo": "un solo documento: si verifica come fascicolo (o si colloca in un corpus dal fascicolo)"}
    if (p / "caso.json").exists():
        return {"percorso": str(p.resolve()), "modo": "fascicolo", "documenti": None, "caso": True,
                "motivo": "c'è un caso.json: è un fascicolo già descritto (ruoli, requisiti, rilievi)"}
    from .editor_modelli import testi_da, prova
    from . import libreria
    file = [x for x in p.iterdir() if x.is_file() and x.suffix.lower() in _DOC]
    out = {"percorso": str(p.resolve()), "documenti": len(file)}
    if len(file) < 4:
        out.update(modo="fascicolo", motivo=f"{len(file)} documenti: troppo pochi per un corpus (ne servono almeno 4); "
                                            "si verificano come fascicolo, con un principale e gli allegati")
        return out
    testi = testi_da(str(p))
    campione = dict(list(testi.items())[:15])
    sim = _titoli_simili(campione)
    # il modello della libreria che riconosce più documenti del campione
    migliore, quota = None, 0.0
    for k, m in libreria.elenco().items():
        try:
            r = prova(m, campione)
        except Exception:
            continue
        q = r.get("utilizzabili", 0) / max(r.get("totale", 1), 1)
        if q > quota:
            migliore, quota = k, q
    out.update(somiglianza=round(sim, 3), modello=migliore if quota >= 0.5 else None, quota_modello=round(quota, 2))
    if quota >= 0.5 or sim >= 0.25:
        perche = (f"il modello «{migliore}» riconosce abbastanza sezioni in {quota:.0%} dei {len(campione)} documenti esaminati" if quota >= 0.5
                  else f"i titoli di sezione si somigliano (indice {sim:.2f}): documenti dello stesso tipo, modello emerso dal corpus")
        out.update(modo="corpus", motivo=f"{len(file)} documenti; {perche}")
    else:
        out.update(modo="fascicolo", motivo=f"{len(file)} documenti con titoli diversi fra loro (indice {sim:.2f}): "
                                            "sembrano un fascicolo, cioè un principale con allegati di tipo diverso")
    return out


def _documento_del_corpus(cartella: str, ident: str) -> Path | None:
    """Il file di un corpus a partire dal nome con cui il laboratorio lo mostra."""
    c = Path(cartella).expanduser()
    for x in sorted(c.iterdir()):
        if x.is_file() and x.suffix.lower() in _DOC and re.sub(r"^gare_\d{4}__", "", x.stem) == ident:
            if x.suffix.lower() == ".txt":
                pdf = x.with_suffix(".pdf")      # il PDF originale, se c'è, accanto al testo estratto
                return pdf if pdf.exists() else x
            return x
    return None


def confronto_schema(base: Path, caso: str, modello: str) -> dict:
    """Il principale del fascicolo confrontato con un modello della libreria (`bisso schema` dall'interfaccia)."""
    from collections import Counter
    from . import schema
    from .modello import Caso
    c = Caso.carica(Path(caso).expanduser())
    princ = next((k for k in c.documenti if c.ruolo(k) == "principale"), None)
    if not princ:
        raise ValueError("il fascicolo non ha un documento principale")
    doc = c.percorso_doc(princ).resolve()
    sc = schema.carica_schema(modello)
    # le fonti dello schema, se sono documenti del fascicolo (per id o per titolo), si ritrovano alla lettera
    fonti = {}
    for k, m in c.documenti.items():
        for nome in {k, m.get("titolo", "")}:
            if nome and any((e.get("fonte") or {}).get("doc") == nome for e in sc.get("elementi", [])):
                fonti[nome] = c.percorso_doc(k)
    pulito = lambda x: re.sub(r"[^\w\-]+", "_", x)
    out = base / f"schema-{pulito(Path(c.cartella).name)}-{pulito(modello)}"
    r = schema.esegui(sc, doc, fonti, None, out)
    n = Counter(x["esito"] for x in r["confronto"]["righe"])
    rel = (out / "schema.html").resolve().relative_to(base.resolve())
    return {"pagina": f"/fascicolo/schema/{rel.as_posix()}", "elementi": len(r["confronto"]["righe"]), "titolo": n["titolo"],
            "testo": n["solo nel testo"], "assenti": n["assente"] + n["parte assente"]}


AVVIO = r"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BISSO</title><style>
:root{--bg:#070c10;--pan:#0e161c;--line:#1c2a32;--ink:#d9e4e8;--mute:#7d929c;--acc:#4fd1e0;--warn:#ffb547;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 "IBM Plex Sans",system-ui,sans-serif}
main{max-width:1060px;margin:0 auto;padding:34px 22px 60px}h1{margin:0;font-size:30px}h1 b{color:var(--acc)}.sub{color:var(--mute);font:12.5px var(--mono)}
.due{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:26px 0}.scheda{background:var(--pan);border:1px solid var(--line);border-radius:14px;padding:18px 20px;cursor:pointer;transition:border-color .2s,transform .2s}
.scheda:hover{border-color:var(--acc);transform:translateY(-2px)}.scheda.prop{border-color:var(--acc);box-shadow:0 0 0 1px var(--acc) inset}.scheda h2{margin:0 0 6px;font-size:19px}.scheda h2 span{font:600 11px var(--mono);color:#04141a;background:var(--acc);border-radius:4px;padding:2px 6px;margin-left:8px;display:none}
.scheda.prop h2 span{display:inline}.scheda ul{margin:8px 0 0;padding-left:18px;color:#b8c7cd;font-size:13.5px}.scheda p{margin:0;color:#b8c7cd;font-size:14px}
.barra{display:flex;gap:8px}input{flex:1;background:#0a1116;color:var(--ink);border:1px solid var(--line);border-radius:8px;padding:10px 12px;font:14px var(--mono)}
button{background:var(--acc);color:#04141a;border:0;border-radius:8px;padding:10px 16px;font:600 14px var(--mono);cursor:pointer}button.sec{background:#1c2a32;color:var(--ink)}
#sf{font:12.5px var(--mono);max-height:220px;overflow:auto;border:1px solid var(--line);border-radius:8px;margin-top:6px;display:none}#sf div{padding:4px 9px;cursor:pointer}#sf div:hover{background:#13232b}
#esito{margin-top:12px;color:#b8c7cd;font-size:14px;min-height:22px}#esito b{color:var(--acc)}.recenti{margin-top:26px}.recenti a{display:block;color:var(--acc);font:13px var(--mono);text-decoration:none;padding:3px 0}
nav a{color:var(--acc);font:600 13px var(--mono);text-decoration:none;margin-left:16px}header{display:flex;justify-content:space-between;align-items:baseline}
</style></head><body><main>
<header><div><h1><b>BISSO</b></h1><div class="sub">verifica visiva e verificabile della coerenza dei documenti · __VER__ · tutto in locale</div></div>
<nav><a href="/fascicolo">Fascicolo</a><a href="/corpus">Corpus</a><a href="/sentinella" title="ANAC, Gazzetta Ufficiale, CSIRT Italia, CERT-AgID: cosa è uscito e cosa ti riguarda">Sentinella</a><a href="/guida" target="_blank">Guida</a></nav></header>
<p style="margin-top:26px">Indica una cartella o un documento. BISSO guarda cosa contiene e propone come lavorarci; la scelta resta tua.</p>
<div class="barra"><input id="p" placeholder="~/Downloads/piao/txt  oppure  ~/Downloads/relazione.pdf"><button class="sec" id="bsf">Sfoglia</button><button id="ril">Riconosci</button></div>
<div id="sf"></div><div id="esito"></div>
<div class="due">
<div class="scheda" id="s-fascicolo"><h2>Un fascicolo<span>proposto</span></h2><p>Un documento principale con i suoi allegati, le versioni precedenti e le fonti: una gara con il disciplinare e i capitolati, una relazione con il contratto e il piano.</p>
<ul><li>affermazioni confrontate fra documenti e con le fonti esterne</li><li>ogni rilievo con citazioni ritrovate alla lettera</li><li>report, regia e confronto con lo schema</li><li>poi: collocare il principale in un corpus dello stesso tipo</li></ul></div>
<div class="scheda" id="s-corpus"><h2>Un corpus<span>proposto</span></h2><p>Molti documenti che dovrebbero derivare da uno stesso modello: disciplinari sul bando tipo, PIAO sullo schema del DM 132/2022, atti e progetti su un formato comune.</p>
<ul><li>scheletri e morfometria con landmark</li><li>chi ha copiato da chi: cladogramma MP/ML con bootstrap, network</li><li>confronto fra testi, linkage disequilibrium</li><li>poi: aprire un documento del corpus come fascicolo</li></ul></div>
</div>
<div class="recenti" id="rec"></div>
</main><script>
const $=s=>document.querySelector(s),esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
let R=null;
async function sf(p,file){const r=await fetch('/cartelle?p='+encodeURIComponent(p||$('#p').value||'~')).then(r=>r.json());if(r.errore)return;$('#p').value=r.p;const s=$('#sf');s.style.display='block';
 s.innerHTML=`<div data-p="${esc(r.su)}">↑ ..</div>`+r.cartelle.map(c=>`<div data-p="${esc(r.p+'/'+c)}">▸ ${esc(c)}</div>`).join('')+r.file.map(f=>`<div data-f="${esc(r.p+'/'+f)}" style="color:var(--acc)">· ${esc(f)}</div>`).join('')+`<div style="color:var(--mute)">${r.documenti} documenti qui</div>`;
 s.querySelectorAll('[data-p]').forEach(d=>d.onclick=()=>sf(d.dataset.p));s.querySelectorAll('[data-f]').forEach(d=>d.onclick=()=>{$('#p').value=d.dataset.f;s.style.display='none';riconosci()})}
$('#bsf').onclick=()=>sf();
async function riconosci(){const p=$('#p').value.trim();if(!p)return;$('#sf').style.display='none';$('#esito').textContent='guardo cosa contiene…';
 R=await fetch('/rileva?p='+encodeURIComponent(p)).then(r=>r.json());if(R.errore){$('#esito').textContent=R.errore;return}
 $('#esito').innerHTML=`<b>${R.modo==='corpus'?'Corpus':'Fascicolo'}</b>: ${esc(R.motivo)}${R.modello?` · modello proposto <b>${esc(R.modello)}</b>`:''}. Clic su una delle due schede per aprirlo.`;
 ['fascicolo','corpus'].forEach(m=>$('#s-'+m).classList.toggle('prop',R.modo===m))}
$('#ril').onclick=riconosci;$('#p').onkeydown=e=>{if(e.key==='Enter')riconosci()};
$('#s-corpus').onclick=()=>{const p=R?R.percorso:$('#p').value.trim();location.href='/corpus'+(p?'?cartella='+encodeURIComponent(p)+(R&&R.modello?'&modello='+encodeURIComponent(R.modello):''):'')};
$('#s-fascicolo').onclick=async()=>{const p=R?R.percorso:$('#p').value.trim();if(!p){location.href='/fascicolo';return}
 const r=await fetch('/fascicolo/prepara',{method:'POST',body:JSON.stringify({percorso:p})}).then(r=>r.json());if(r.errore){$('#esito').textContent=r.errore;return}location.href='/fascicolo?caso='+encodeURIComponent(r.caso)};
fetch('/recenti').then(r=>r.json()).then(v=>{if(v.length)$('#rec').innerHTML='<div class="sub">FASCICOLI RECENTI</div>'+v.map(x=>`<a href="/fascicolo?caso=${encodeURIComponent(x.caso)}">${esc(x.titolo)} <span style="color:var(--mute)">· ${esc(x.data)}</span></a>`).join('')});
</script></body></html>"""


SENTINELLA = Path.cwd() / "sentinella_esiti"
_SENT_LOCK = threading.Lock()


class _PolsoPigro:
    """Il thread del polso parte solo alla prima richiesta (nessuna rete all'avvio dell'app né nei test)."""
    _p = None

    def leggi(self):
        if self._p is None:
            from .osservatorio import Polso
            _PolsoPigro._p = Polso()
        return self._p.leggi()


POLSO = _PolsoPigro()


def esegui_sentinella(cfg: dict, out: Path | None = None) -> Path:
    """Una scansione alla volta; gli eventi vanno alla console dal vivo e nel report che li rigioca."""
    from datetime import datetime
    from . import sentinella, trace
    if not _SENT_LOCK.acquire(blocking=False):
        raise RuntimeError("una scansione è già in corso")
    eventi: list[dict] = []
    import time
    t0 = time.perf_counter_ns()

    def raccogli(e):                    # tempi propri: la traccia globale può non essere avviata
        if str(e.get("tipo", "")).startswith("sentinella_"):
            eventi.append({**e, "t_us": round((time.perf_counter_ns() - t0) / 1000, 1)})
    togli = trace.ascolta(raccogli)
    try:
        cfg.setdefault("cache", str(SENTINELLA / "cache"))
        es = sentinella.scansiona(cfg)
    finally:
        togli()
        _SENT_LOCK.release()
    out = out or SENTINELLA / datetime.now().strftime("%Y%m%d-%H%M%S")
    sentinella.salva(es, out, eventi)
    return out


def crea_gestore(cartella: str | Path = "casi_privati", esiti_lab: Path | None = None, caso: str | None = None):
    base = Path(cartella)
    base.mkdir(parents=True, exist_ok=True)
    gui._Gestore.base = base
    gui._Gestore.caso = (Path(caso).expanduser().resolve().parent if caso and Path(caso).is_file()
                         else Path(caso).expanduser().resolve() if caso else None)
    G = lab.gestore(esiti_lab)
    Fascicolo = gui._Gestore

    class App(G, Fascicolo):
        server_version = f"BISSO/{__version__}"

        def log_message(self, *a):
            pass

        def _osservatorio(self, cosa: str, q: dict):
            from . import osservatorio as o
            from .sentinella import Rete, leggi_inventario
            try:
                if cosa == "rete":
                    return self._json(200, o.contatori())
                if cosa == "polso":
                    return self._json(200, {"siti": POLSO.leggi()})
                if cosa == "terre":
                    return self._json(200, o.terre())
                if cosa == "radar":
                    from .cloudflare import radar
                    return self._json(200, radar(SENTINELLA / "cache"))
                if cosa == "config":
                    return self._json(200, {k: v for k, v in o.OSS.items() if not k.startswith("_")})
                rete = Rete(SENTINELLA / "cache")
                if cosa == "satelliti":
                    return self._json(200, o.satelliti(rete))
                if cosa == "notizie":
                    inv = q.get("inventario", [""])[0]
                    try:
                        lista = leggi_inventario(inv) if inv else []
                    except OSError:
                        lista = []
                    return self._json(200, {"voci": o.notizie(rete, lista)})
            except Exception as x:
                return self._json(500, {"errore": f"{type(x).__name__}: {x}"})
            return self.send_error(404)

        def _html(self, testo: str):
            b = testo.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if u.path in ("/", "/index.html"):
                return self._html(AVVIO.replace("__VER__", __version__))
            if u.path == "/sentinella":
                from .sentinella_pagina import pagina
                return self._html(pagina(live=True))
            if u.path.startswith("/sentinella/oss/"):
                return self._osservatorio(u.path.rsplit("/", 1)[1], parse_qs(u.query))
            m = re.fullmatch(r"/sentinella/esiti/([\w\-]+)/report\.html", u.path)
            if m:
                f = SENTINELLA / m.group(1) / "report.html"
                return self._html(f.read_text(encoding="utf-8")) if f.is_file() else self.send_error(404)
            if u.path == "/rileva":
                try:
                    return self._json(200, rileva(q.get("p", [""])[0]))
                except Exception as x:
                    return self._json(400, {"errore": f"{type(x).__name__}: {x}"})
            if u.path == "/recenti":
                v = []
                for c in sorted(base.glob("*/caso.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:8]:
                    try:
                        t = json.loads(c.read_text(encoding="utf-8")).get("titolo", c.parent.name)
                    except ValueError:
                        continue
                    from datetime import datetime
                    v.append({"caso": str(c.parent.resolve()), "titolo": t,
                              "data": datetime.fromtimestamp(c.stat().st_mtime).strftime("%d/%m/%Y %H:%M")})
                return self._json(200, v)
            if u.path.startswith("/fascicolo/schema/"):
                f = (base / u.path[len("/fascicolo/schema/"):]).resolve()
                if base.resolve() in f.parents and f.is_file():
                    return self._html(f.read_text(encoding="utf-8"))
                return self.send_error(404)
            if u.path == "/fascicolo":
                self.path = "/"
                return Fascicolo.do_GET(self)
            if u.path == "/corpus":
                self.path = "/"
                return G.do_GET(self)
            if u.path == "/flusso" and "id" in q:
                return G.do_GET(self)
            if u.path.startswith(("/flusso", "/morfospazio/", "/caso")):
                return Fascicolo.do_GET(self)
            if u.path.startswith("/esiti/"):
                m = re.fullmatch(r"/esiti/([\w\-]+)/(report|regia)\.html", u.path)
                if m and (base / m.group(1) / "esiti").is_dir():
                    return Fascicolo.do_GET(self)
                return G.do_GET(self)
            return G.do_GET(self)

        def do_POST(self):
            u = urlparse(self.path)
            if u.path == "/sentinella/avvia":
                n = int(self.headers.get("Content-Length", 0))
                try:
                    cfg = json.loads(self.rfile.read(n) or b"{}")
                    cart = esegui_sentinella(cfg)
                    return self._json(200, {"cartella": str(cart), "report": f"/sentinella/esiti/{cart.name}/report.html"})
                except Exception as x:
                    return self._json(400, {"errore": f"{type(x).__name__}: {x}"})
            if u.path in ("/analizza", "/scheletro"):
                return Fascicolo.do_POST(self)
            if u.path == "/fascicolo/schema":
                n = int(self.headers.get("Content-Length", 0))
                cfg = json.loads(self.rfile.read(n) or b"{}")
                try:
                    return self._json(200, confronto_schema(base, cfg["caso"], cfg["modello"]))
                except (KeyError, ValueError, OSError) as x:
                    return self._json(400, {"errore": f"{type(x).__name__}: {x}"})
            if u.path in ("/fascicolo/prepara", "/fascicolo/da-corpus"):
                n = int(self.headers.get("Content-Length", 0))
                cfg = json.loads(self.rfile.read(n) or b"{}")
                try:
                    if u.path == "/fascicolo/da-corpus":
                        f = _documento_del_corpus(cfg["cartella"], cfg["id"])
                        if not f:
                            return self._json(404, {"errore": f"file di «{cfg['id']}» non trovato in {cfg['cartella']}"})
                        percorso = f
                    else:
                        percorso = Path(cfg["percorso"])
                    return self._json(200, {"caso": str(gui.caso_da_percorso(base, percorso).resolve())})
                except (KeyError, ValueError, OSError) as x:
                    return self._json(400, {"errore": str(x)})
            return G.do_POST(self)

    return App


def server(porta: int = 8765, **kw) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer(("127.0.0.1", porta), crea_gestore(**kw))
    srv.daemon_threads = True
    global _ASCOLTO
    if not _ASCOLTO:                   # la console dei fascicoli riceve la traccia (una volta sola per processo)
        from . import trace
        trace.ascolta(gui.BUS.metti)
        _ASCOLTO = True
    return srv


def avvia(porta: int = 8765, apri: bool = True, cartella: str | Path = "casi_privati", esiti_lab: Path | None = None,
          caso: str | None = None, inizio: str = "/"):
    srv = server(porta, cartella=cartella, esiti_lab=esiti_lab, caso=caso)
    url = f"http://127.0.0.1:{porta}{inizio}"
    print(f"BISSO {__version__} su http://127.0.0.1:{porta}/ (solo questa macchina) · fascicoli in "
          f"{Path(cartella).resolve()} · esiti dei corpus in {Path(esiti_lab or Path.cwd() / 'lab_esiti').resolve()} · Ctrl+C per chiudere")
    if apri:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
