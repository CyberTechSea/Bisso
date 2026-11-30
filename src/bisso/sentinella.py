"""Sentinella: scorre fonti pubbliche (ANAC, Gazzetta Ufficiale, CSIRT Italia, CERT-AgID) e dice cosa tocca chi lavora.

Ogni voce trovata passa per tre filtri, tutti verificabili:

  temi       espressioni regolari dichiarate in dati/sentinella.json (contratti, NIS, IA, CAD, accessibilità, ...);
  catalogo   la voce cita un atto che BISSO usa nei suoi controlli (dati/norme_it.json, atti_digitale.json,
             requisiti_anac.json)? Allora il catalogo potrebbe essere invecchiato: la sentinella lo segnala;
  inventario la voce nomina un prodotto o un fornitore dell'elenco dell'utente (un nome per riga)? «Ti riguarda».

Per i disciplinari scaricabili dalla pubblicità legale ANAC la sentinella esegue il rilevatore «requisiti».

Cortesia verso i siti: pausa minima fra due richieste allo stesso host, tetto di richieste per scansione,
robots.txt rispettato, stop immediato dell'host a un 429/503 o a una pagina con captcha (i captcha non si
aggirano: la voce resta «da scaricare a mano»). Le risposte vanno in cache con la data: rilanciare la scansione
non ripete le richieste già fatte nella finestra di validità.

Tutto quello che succede diventa un evento della traccia: la dashboard lo mostra dal vivo e, a scansione finita,
lo stesso flusso salvato nel report la rigioca identica.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
import urllib.robotparser
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

from . import __version__, trace

DATI = Path(__file__).parent / "dati"
CONFIG = json.loads((DATI / "sentinella.json").read_text(encoding="utf-8"))
_MODIFICA = re.compile(r"modific|correttiv|integrativ|abrog|sostitu|proroga|differiment", re.I)
_CAPTCHA = re.compile(r"captcha|g-recaptcha|hcaptcha|cf-challenge|are you a robot|verifica di sicurezza", re.I)


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ cortesia
@dataclass
class Host:
    nome: str
    intervallo: float
    massimo: int
    richieste: int = 0
    cache: int = 0
    attese_ms: float = 0.0
    ultimo: float = 0.0
    fermo: str = ""                       # motivo dello stop, vuoto se attivo
    robots: urllib.robotparser.RobotFileParser | None = None


class Rete:
    """Richieste HTTP con le regole di cortesia e la cache. `sessione` si può sostituire nei test."""

    def __init__(self, cache: Path, offline: bool = False, sessione=None, validita_feed_h: float = 1.0,
                 contatto: str = ""):
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.offline, self.validita = offline, validita_feed_h * 3600
        if sessione is None:
            import requests
            sessione = requests.Session()
        self.s = sessione
        ua = f"BISSO-sentinella/{__version__} (+verifica documentale PA{'; ' + contatto if contatto else ''})"
        try:
            self.s.headers["User-Agent"] = ua
        except (AttributeError, TypeError):
            pass
        self.ua = ua
        self.host: dict[str, Host] = {}
        self.dormi = time.sleep

    def _host(self, url: str, intervallo: float, massimo: int) -> Host:
        n = urlparse(url).netloc
        if n not in self.host:
            self.host[n] = Host(n, intervallo, massimo)
        return self.host[n]

    def _chiave(self, url: str, params: dict | None) -> Path:
        h = hashlib.sha256((url + json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()[:24]
        return self.cache / f"{urlparse(url).netloc}-{h}.json"

    def _robots_ok(self, h: Host, url: str) -> bool:
        if h.robots is None:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = self.s.get(f"{urlparse(url).scheme}://{h.nome}/robots.txt", timeout=10)
                rp.parse(r.text.splitlines() if getattr(r, "status_code", 404) == 200 else [])
            except Exception:
                rp.parse([])
            h.robots = rp
            h.richieste += 1
        return h.robots.can_fetch(self.ua, url)

    def get(self, sorgente: str, url: str, params: dict | None = None, intervallo: float = 2.0, massimo: int = 30,
            permanente: bool = False, binario: bool = False) -> dict:
        """{'stato', 'testo'|'byte', 'tipo', 'cache', 'consultata'}; stato 'fermo' se l'host è stato fermato."""
        h = self._host(url, intervallo, massimo)
        f = self._chiave(url, params)
        if f.exists():
            rec = json.loads(f.read_text(encoding="utf-8"))
            eta = time.time() - rec.get("t", 0)
            if permanente or eta < self.validita or self.offline:
                h.cache += 1
                trace.evento("sentinella_rete", sorgente=sorgente, host=h.nome, url=url, stato=rec["stato"], cache=True,
                             attesa_ms=0, richieste=h.richieste, massimo=h.massimo)
                if binario and rec.get("file"):
                    rec["byte"] = (self.cache / rec["file"]).read_bytes()
                return rec
        if self.offline:
            trace.evento("sentinella_rete", sorgente=sorgente, host=h.nome, url=url, stato="offline", cache=False,
                         attesa_ms=0, richieste=h.richieste, massimo=h.massimo)
            return {"stato": "offline"}
        if h.fermo:
            return {"stato": "fermo", "motivo": h.fermo}
        if h.richieste >= h.massimo:
            self._ferma(h, f"tetto di {h.massimo} richieste per scansione raggiunto")
            return {"stato": "fermo", "motivo": h.fermo}
        if not self._robots_ok(h, url):
            trace.evento("sentinella_rete", sorgente=sorgente, host=h.nome, url=url, stato="robots", cache=False,
                         attesa_ms=0, richieste=h.richieste, massimo=h.massimo)
            return {"stato": "robots"}
        attesa = max(0.0, h.intervallo - (time.monotonic() - h.ultimo)) if h.ultimo else 0.0
        if attesa:
            self.dormi(attesa)
        h.attese_ms += attesa * 1000
        try:
            r = self.s.get(url, params=params, timeout=25)
            stato, tipo = r.status_code, r.headers.get("content-type", "")
            corpo = r.content if binario else r.text
        except Exception as e:                         # rete assente, DNS, TLS: l'host si ferma, la scansione no
            stato, tipo, corpo = "errore", "", str(e)[:200]
        h.ultimo, h.richieste = time.monotonic(), h.richieste + 1
        trace.evento("sentinella_rete", sorgente=sorgente, host=h.nome, url=url, stato=stato, cache=False,
                     attesa_ms=round(attesa * 1000), richieste=h.richieste, massimo=h.massimo)
        if stato in (429, 503):
            self._ferma(h, f"il sito ha risposto {stato}: rallentare")
            return {"stato": stato}
        if stato == "errore":
            self._ferma(h, f"irraggiungibile ({corpo[:80]})")
            return {"stato": "errore", "motivo": corpo}
        anteprima = corpo[:20000].decode("utf-8", "replace") if isinstance(corpo, bytes) else corpo[:20000]
        if stato == 200 and "html" in tipo and _CAPTCHA.search(anteprima):
            self._ferma(h, "pagina con captcha: non si aggira, i documenti vanno presi a mano")
            return {"stato": "captcha"}
        rec = {"stato": stato, "tipo": tipo, "url": url, "parametri": params or {}, "consultata": _ora(), "t": time.time()}
        if binario:
            nome = f.stem + ".bin"
            (self.cache / nome).write_bytes(corpo)
            rec["file"] = nome
        else:
            rec["testo"] = corpo
        if stato == 200:
            f.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        if binario:
            rec["byte"] = corpo
        return rec

    def _ferma(self, h: Host, motivo: str):
        if not h.fermo:
            h.fermo = motivo
            trace.evento("sentinella_host", host=h.nome, stato="fermo", motivo=motivo, richieste=h.richieste)


# ------------------------------------------------------------------ lettura delle sorgenti
def _testo_xml(el, *nomi) -> str:
    for n in nomi:
        x = el.find(n)
        if x is not None and (x.text or "").strip():
            return x.text.strip()
        for y in el:                                    # namespace (content:encoded, atom:...)
            if y.tag.split("}")[-1] == n.split(":")[-1] and (y.text or "").strip():
                return y.text.strip()
    return ""


def leggi_rss(xml: str) -> list[dict]:
    """RSS 2.0 o Atom → [{'id','titolo','link','data','testo'}]."""
    radice = ET.fromstring(xml.encode() if isinstance(xml, str) else xml)
    voci = [e for e in radice.iter() if e.tag.split("}")[-1] in ("item", "entry")]
    out = []
    for v in voci:
        link = _testo_xml(v, "link")
        if not link:
            lk = next((y for y in v if y.tag.split("}")[-1] == "link"), None)
            link = lk.get("href", "") if lk is not None else ""
        quando = _testo_xml(v, "pubDate", "published", "updated", "date")
        try:
            d = parsedate_to_datetime(quando).date().isoformat()
        except (TypeError, ValueError):
            d = quando[:10] if re.match(r"\d{4}-\d\d-\d\d", quando) else ""
        testo = re.sub(r"<[^>]+>", " ", _testo_xml(v, "encoded", "description", "summary", "content"))
        out.append({"id": _testo_xml(v, "guid", "id") or link, "titolo": re.sub(r"\s+", " ", _testo_xml(v, "title")),
                    "link": link, "data": d, "testo": re.sub(r"\s+", " ", testo).strip()[:1500]})
    return out


def _campo(d, *nomi, predef=""):
    """Primo valore non vuoto per uno dei nomi, cercato a qualunque profondità (l'API PVL annida i campi in
    templates → sections → fields/items). I nomi si provano in ordine; 'scoreDetails' si salta."""
    for n in nomi:
        pila = [d]
        while pila:
            x = pila.pop(0)
            if isinstance(x, dict):
                if x.get(n) not in (None, "", []):
                    return x[n]
                pila += [v for k, v in x.items() if k != "scoreDetails" and isinstance(v, (dict, list))]
            elif isinstance(x, list):
                pila += [v for v in x if isinstance(v, (dict, list))]
    return predef


def leggi_pvl(dati) -> tuple[list[dict], int | None]:
    """Risposta dell'API PVL → (voci, totale). Robusto alla forma della pagina (lista, 'content', 'data', ...)."""
    if isinstance(dati, list):
        lista, tot = dati, None
    else:
        lista = next((dati[k] for k in ("content", "data", "risultati", "items", "avvisi", "result") if
                      isinstance(dati.get(k), list)), [])
        tot = next((int(dati[k]) for k in ("totalElements", "totale", "total", "count") if isinstance(dati.get(k), (int, float))), None)
    out = []
    for a in lista:
        if not isinstance(a, dict):
            continue
        cig = _campo(a, "cig", "CIG")
        links = _campo(a, "documenti_di_gara_link", "documentiDiGaraLink", "link_documenti", predef="")
        if isinstance(links, str):
            links = [links] if links else []
        quando = str(_campo(a, "data_pubblicazione", "dataPubblicazione", "dataPubblicazioneAvviso", predef=""))
        m = re.match(r"(\d{2})/(\d{2})/(\d{4})", quando)        # gg/mm/aaaa oppure ISO 8601
        d = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else quando[:10]
        tip = str(_campo(a, "tipologia")).replace("_", " ").lower()
        ogg = str(_campo(a, "titolo", "oggetto", "oggetto_gara", "descrizione"))
        out.append({"id": str(_campo(a, "idAvviso", "id_avviso", "id", predef=cig)) or cig,
                    "titolo": (f"{ogg} ({tip})" if tip and ogg else ogg or tip)[:300],
                    "emittente": str(_campo(a, "denominazione_amministrazione", "denominazioneAmministrazione",
                                            "stazione_appaltante")),
                    "cig": cig, "link": links[0] if links else "", "documenti": links, "data": d,
                    "testo": " ".join(str(_campo(a, k)) for k in ("descrizione", "natura_principale", "luogo_istat"))[:1500]})
    return out, tot


def leggi_kev(dati: dict) -> list[dict]:
    """Catalogo CISA Known Exploited Vulnerabilities → voci (una per CVE)."""
    out = []
    for v in dati.get("vulnerabilities", []):
        cve = v.get("cveID", "")
        out.append({"id": cve, "emittente": "CISA",
                    "titolo": f"{cve} · {v.get('vendorProject', '')} {v.get('product', '')}: {v.get('vulnerabilityName', '')}"[:300],
                    "link": f"https://nvd.nist.gov/vuln/detail/{cve}", "data": v.get("dateAdded", ""),
                    "testo": " ".join(str(v.get(k, "")) for k in ("vendorProject", "product", "shortDescription"))[:1500]
                             + (" ransomware" if v.get("knownRansomwareCampaignUse") == "Known" else ""),
                    "scadenza": v.get("dueDate", "")})
    return out


_EMITTENTE = re.compile(r"^([A-Z][A-Z'’ ,.\-]{6,}?)\s+-\s+(?:DECRETO|DELIBERA|DETERMINA|ORDINANZA|COMUNICATO|PROVVEDIMENTO|"
                        r"CIRCOLARE|AVVISO)")
_TIPO = re.compile(r"^(LEGGE|DECRETO[- ]LEGGE|DECRETO LEGISLATIVO|DECRETO DEL PRESIDENTE[^,]*|DECRETO)\b")


def emittente(v: dict, sorgente: dict) -> str:
    if v.get("emittente"):
        return v["emittente"]
    t = v.get("titolo", "")
    m = _EMITTENTE.match(t)
    if m:
        return m.group(1).strip().title()
    m = _TIPO.match(t)
    if m:
        return "Parlamento e Governo" if m.group(1).startswith(("LEGGE", "DECRETO-LEGGE", "DECRETO LEGGE",
                                                                  "DECRETO LEGISLATIVO", "DECRETO DEL")) else "Governo"
    return sorgente["nome"].split("·")[0].strip()


# ------------------------------------------------------------------ catalogo, temi, inventario
_TIPI = {"dlgs": r"(?:decreto legislativo|d\.\s?lgs\.?)", "dl": r"(?:decreto[- ]legge|d\.\s?l\.)",
         "legge": r"(?:legge|l\.)", "dpr": r"(?:d\.?p\.?r\.?|decreto del presidente della repubblica)"}


def catalogo() -> list[dict]:
    """Gli atti che BISSO usa nei controlli, con l'espressione che li riconosce in un testo e il file che li contiene."""
    voci = []
    norme = json.loads((DATI / "norme_it.json").read_text(encoding="utf-8"))
    for k, v in norme.items():
        if k.startswith("_") or ":" not in k:
            continue
        tipo, estremi = k.split(":", 1)
        num, anno = estremi.split("/")
        rx = rf"\b{num}/{anno}\b|{_TIPI.get(tipo, tipo)}[^.;]{{0,45}}?\b{anno}\b[^.;]{{0,8}}?n\.\s?{num}\b"
        voci.append({"chiave": k, "titolo": v.get("titolo", k), "file": "norme_it.json", "rx": rx})
    atti = json.loads((DATI / "atti_digitale.json").read_text(encoding="utf-8"))
    for k, v in atti.get("determinazioni", {}).items():
        num = k.split(":", 1)[1]
        voci.append({"chiave": k, "titolo": f"{v.get('autorita', '')} {num} · {v.get('oggetto', '')[:70]}",
                     "file": "atti_digitale.json", "rx": rf"\b{re.escape(num)}\b"})
    for k, v in atti.get("ue", {}).items():
        if k.startswith("_"):
            continue
        m = re.match(r"3(\d{4})[RL](\d{4})", k)
        if m:
            voci.append({"chiave": k, "titolo": v.get("titolo", k), "file": "atti_digitale.json",
                         "rx": rf"\b{m.group(1)}/{int(m.group(2))}\b"})
    voci.append({"chiave": "requisiti:art100", "titolo": "art. 100 d.lgs. 36/2023 (requisiti speciali, regole R1–R6)",
                 "file": "requisiti_anac.json", "rx": r"articolo 100\b[^.;]{0,40}36/2023|art\.\s?100[^.;]{0,30}36/2023"})
    for v in voci:
        v["_rx"] = re.compile(v["rx"], re.I)
    return voci


def temi(testo: str, conf: dict | None = None) -> list[str]:
    conf = conf or CONFIG["temi"]
    return [k for k, t in conf.items() if re.search(t["rx"], testo, re.I)]


def leggi_inventario(p: str | Path | None) -> list[str]:
    if not p:
        return []
    righe = Path(p).expanduser().read_text(encoding="utf-8").splitlines()
    return [r.strip() for r in righe if r.strip() and not r.lstrip().startswith("#") and len(r.strip()) >= 3]


def nel_inventario(testo: str, inv: list[str]) -> list[str]:
    return [x for x in inv if re.search(rf"(?<![\w-]){re.escape(x)}(?![\w-])", testo, re.I)]


# ------------------------------------------------------------------ memoria fra scansioni
class Memoria:
    """Le voci già viste (per sorgente) restano in un file: «nuova» vuol dire mai vista prima."""

    def __init__(self, p: Path):
        self.p = Path(p)
        try:
            self.d = json.loads(self.p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.d = {}

    def nuova(self, sorgente: str, ident: str) -> bool:
        s = self.d.setdefault(sorgente, {})
        if ident in s:
            return False
        s[ident] = date.today().isoformat()
        return True

    def salva(self):
        self.p.parent.mkdir(parents=True, exist_ok=True)
        self.p.write_text(json.dumps(self.d, ensure_ascii=False, indent=0), encoding="utf-8")


# ------------------------------------------------------------------ scansione
@dataclass
class Esito:
    voci: list[dict] = field(default_factory=list)
    clausole: list[dict] = field(default_factory=list)
    sorgenti: dict[str, dict] = field(default_factory=dict)
    host: dict[str, dict] = field(default_factory=dict)


def _pdf_testo(b: bytes) -> str:
    import tempfile
    from .ingest import _pdf
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as t:
        t.write(b)
        nome = t.name
    try:
        return "\f".join(_pdf(Path(nome), ocr=False))
    finally:
        Path(nome).unlink(missing_ok=True)


def scansiona(cfg: dict, rete: Rete | None = None) -> Esito:
    """cfg: sorgenti (id), giorni, parole (PVL), max_disciplinari, inventario, cache, memoria, offline."""
    oggi = date.today()
    giorni = int(cfg.get("giorni", 7))
    rete = rete or Rete(Path(cfg.get("cache", "cache_sentinella")).expanduser(), offline=cfg.get("offline", False),
                        contatto=cfg.get("contatto", ""))
    mem = Memoria(Path(cfg.get("memoria", Path(rete.cache) / "viste.json")).expanduser())
    inv = cfg.get("_inventario") or leggi_inventario(cfg.get("inventario"))
    cat = catalogo()
    scelte = cfg.get("sorgenti") or [s["id"] for s in CONFIG["sorgenti"]]
    sorgenti = [s for s in CONFIG["sorgenti"] if s["id"] in scelte]
    es = Esito()
    trace.evento("sentinella_avvio", sorgenti=[{"id": s["id"], "nome": s["nome"], "ambito": s["ambito"],
                                                "verificato": s.get("verificato")} for s in sorgenti],
                 temi={k: {"nome": t["nome"], "colore": t["colore"]} for k, t in CONFIG["temi"].items()},
                 giorni=giorni, inventario=len(inv), catalogo=len(cat), offline=bool(cfg.get("offline")))
    da_scaricare: list[dict] = []
    for s in sorgenti:
        info = {"nome": s["nome"], "voci": 0, "nuove": 0, "pertinenti": 0, "stato": "ok", "url": s["url"]}
        es.sorgenti[s["id"]] = info
        trace.evento("sentinella_sorgente", id=s["id"], nome=s["nome"], stato="in lettura")
        voci: list[dict] = []
        try:
            if s["tipo"] == "rss":
                r = rete.get(s["id"], s["url"], intervallo=s.get("intervallo_s", 3), massimo=s.get("massimo", 5))
                if r.get("stato") != 200:
                    info["stato"] = f"non letta ({r.get('stato')})"
                    if r.get("motivo"):
                        info["motivo"] = r["motivo"]
                else:
                    voci = leggi_rss(r["testo"])
            elif s["tipo"] == "kev":
                r = rete.get(s["id"], s["url"], intervallo=s.get("intervallo_s", 3), massimo=s.get("massimo", 3))
                if r.get("stato") != 200:
                    info["stato"] = f"non letta ({r.get('stato')})"
                else:
                    voci = leggi_kev(json.loads(r["testo"]))
            elif s["tipo"] == "pvl":
                parole = cfg.get("parole") or ["disciplinare"]
                for p in parole:
                    for pagina in range(int(cfg.get("pagine_pvl", 2))):
                        params = {"keywords": p, "dataPubblicazioneStart": (oggi - timedelta(days=giorni)).strftime("%d/%m/%Y"),
                                  "dataPubblicazioneEnd": oggi.strftime("%d/%m/%Y"), "page": pagina, "size": 50}
                        r = rete.get(s["id"], s["url"], params, intervallo=s.get("intervallo_s", 2),
                                     massimo=s.get("massimo", 40))
                        if r.get("stato") != 200:
                            info["stato"] = f"non letta ({r.get('stato')})"
                            break
                        try:
                            nuove, tot = leggi_pvl(json.loads(r["testo"]))
                        except ValueError:
                            info["stato"] = "risposta non JSON"
                            break
                        voci += nuove
                        if len(nuove) < 50 or (tot is not None and (pagina + 1) * 50 >= tot):
                            break
        except ET.ParseError as e:
            info["stato"] = f"feed non leggibile ({e})"
        visti = set()
        for v in voci:
            if v["id"] in visti:
                continue
            visti.add(v["id"])
            if v.get("data") and v["data"] < (oggi - timedelta(days=giorni)).isoformat() and s["tipo"] in ("rss", "kev"):
                continue
            testo = f"{v['titolo']} {v.get('testo', '')}"
            v["sorgente"], v["ambito"] = s["id"], s["ambito"]
            v["emittente"] = emittente(v, s)
            v["temi"] = temi(testo)
            if s["ambito"] == "contratti" and "contratti" not in v["temi"]:
                v["temi"].append("contratti")
            v["catalogo"] = [{"chiave": c["chiave"], "titolo": c["titolo"], "file": c["file"]}
                             for c in cat if c["_rx"].search(testo)]
            v["inventario"] = nel_inventario(testo, inv)
            v["modifica"] = bool(v["catalogo"]) and bool(_MODIFICA.search(testo))
            v["nuova"] = mem.nuova(s["id"], v["id"])
            v["pertinente"] = bool(v["temi"] or v["catalogo"] or v["inventario"])
            info["voci"] += 1
            info["nuove"] += v["nuova"]
            info["pertinenti"] += v["pertinente"]
            es.voci.append(v)
            trace.evento("sentinella_voce", **{k: v[k] for k in ("sorgente", "id", "titolo", "emittente", "temi",
                                                                 "catalogo", "modifica", "inventario", "nuova", "pertinente",
                                                                 "link", "data")}, cig=v.get("cig", ""))
            if s["tipo"] == "pvl" and v.get("documenti"):
                da_scaricare.append(v)
        trace.evento("sentinella_sorgente", id=s["id"], nome=s["nome"], stato=info["stato"], voci=info["voci"],
                     nuove=info["nuove"], pertinenti=info["pertinenti"])

    # disciplinari: solo i link che portano davvero a un PDF; il resto resta «da scaricare a mano»
    from .rilevatori.requisiti import analizza_testo
    massimo = int(cfg.get("max_disciplinari", 10))
    fatti = 0
    for v in sorted(da_scaricare, key=lambda x: not x["nuova"]):
        if fatti >= massimo:
            break
        for link in v["documenti"][:3]:
            r = rete.get("anac_pvl", link, intervallo=3, massimo=15, permanente=True, binario=True)
            b = r.get("byte") or b""
            stato = r.get("stato")
            if stato == 200 and b[:5] == b"%PDF-":
                fatti += 1
                try:
                    testo = _pdf_testo(b)
                except Exception as e:
                    trace.evento("sentinella_documento", voce=v["id"], link=link, esito=f"illeggibile: {type(e).__name__}")
                    continue
                quando = date.fromisoformat(v["data"]) if re.match(r"\d{4}-\d\d-\d\d$", v.get("data", "")) else None
                a = analizza_testo(v.get("cig") or v["id"], testo, quando)
                trace.evento("sentinella_documento", voce=v["id"], link=link, esito="analizzato",
                             blocco=bool(a["blocco"]), clausole=len(a["trovate"]), testo_vigente=a["testo_vigente"])
                for c in a["trovate"]:
                    for reg in c["regole"]:
                        x = {"voce": v["id"], "cig": v.get("cig", ""), "ente": v["emittente"], "regola": reg,
                             "testo": c["testo"][:240], "link": link, "data": v.get("data", "")}
                        es.clausole.append(x)
                        trace.evento("sentinella_clausola", **x)
                break
            esito = {"captcha": "captcha: da scaricare a mano", "fermo": "sito fermato per cortesia",
                     "robots": "vietato da robots.txt"}.get(stato, "non è un PDF: documenti sul portale della stazione appaltante"
                                                                    if stato == 200 else f"non scaricato ({stato})")
            trace.evento("sentinella_documento", voce=v["id"], link=link, esito=esito)
    mem.salva()
    es.host = {h.nome: {"richieste": h.richieste, "cache": h.cache, "massimo": h.massimo, "intervallo_s": h.intervallo,
                        "attese_ms": round(h.attese_ms), "fermo": h.fermo} for h in rete.host.values()}
    trace.evento("sentinella_fine", voci=len(es.voci), nuove=sum(v["nuova"] for v in es.voci),
                 pertinenti=sum(v["pertinente"] for v in es.voci), clausole=len(es.clausole),
                 ti_riguarda=sum(bool(v["inventario"]) for v in es.voci),
                 catalogo=sum(bool(v["catalogo"]) for v in es.voci), modifiche=sum(v["modifica"] for v in es.voci), host=es.host)
    return es


def salva(es: Esito, out: Path, eventi: list[dict]) -> Path:
    """esito.json, traccia.jsonl e la dashboard in replay (report.html, apribile senza BISSO)."""
    from .sentinella_pagina import pagina
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "esito.json").write_text(json.dumps({"voci": es.voci, "clausole": es.clausole, "sorgenti": es.sorgenti,
                                                "host": es.host}, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(out / "traccia.jsonl", "w", encoding="utf-8") as f:
        for e in eventi:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    (out / "report.html").write_text(pagina(eventi=eventi), encoding="utf-8")
    return out / "report.html"
