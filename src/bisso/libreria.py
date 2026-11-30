"""Libreria dei modelli: i documenti di riferimento da cui ci si aspetta che un corpus derivi.

Un modello è un file JSON con l'elenco ordinato delle sezioni attese. Per ogni sezione: una chiave (il punto
omologo), il titolo del modello e un'espressione regolare che riconosce i titoli omologhi nei documenti.

    {
     "id": "anac-2017",                  nome del file, senza .json
     "nome": "ANAC 1/2017",              etichetta nei grafici (diventa anche il gruppo esterno «[ANAC 1/2017]»)
     "descrizione": "...",
     "dominio": "pa",                    pa (PA ed enti di ricerca) | scienza (progetti scientifici, prossimamente)
     "categoria": "gare",                atti | gare | progetti | istruttorie | programmazione | altro
     "famiglia": "ANAC bando tipo",      i modelli della stessa famiglia competono: vince il più adatto a ogni documento
     "estrazione": "numerata",           numerata (titoli «12. TITOLO») | forma (titoli riconosciuti dalla forma: PIAO)
     "fonte": "https://...",             da dove viene lo schema
     "versione": "2017",
     "sezioni": [{"chiave": "premesse", "titolo": "Premesse", "riconosci": "\\\\bPREMESS"}, ...],

     facoltativi, per il confronto di un singolo documento con il modello (`bisso schema`, fascicolo):
     "parti": {"metodi": "MATERIALI E METODI|METODI", ...},          parti del documento in cui cercare
     "elementi": [{"chiave", "titolo", "cerca", "in", "obbligo", "fonte": {"doc", "rif", "testo"}}, ...],
     "corrispondenze", "natura", "avvertenza"
    }

Lo stesso file serve ai due modi: nel corpus contano le sezioni (i punti omologhi), nel fascicolo gli elementi
(i contenuti attesi, con l'obbligo da cui vengono). Se mancano le sezioni si ricavano dalle parti o dagli
elementi; se mancano gli elementi si ricavano dalle sezioni. Uno schema scritto per un fascicolo
(`schema_relazione.json`) si importa così com'è: `bisso modelli --importa schema.json`.

Si cercano in due posti: i modelli distribuiti con BISSO (bisso/modelli/) e quelli dell'utente
(~/.bisso/modelli/ oppure la cartella indicata da BISSO_MODELLI). Un modello dell'utente con lo stesso id
sostituisce quello distribuito.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

CATEGORIE = {"atti": "Atti e provvedimenti", "gare": "Gare e contratti", "progetti": "Progetti",
             "istruttorie": "Istruttorie e relazioni", "programmazione": "Programmazione (PIAO, piani)",
             "digitale": "Digitale, cyber e IA (RTD, CISO, referente IA)", "altro": "Altro"}
DOMINI = {"pa": "PA ed enti di ricerca", "scienza": "Progetti scientifici"}
_INTERNI = Path(__file__).parent / "modelli"


class Sezioni(list):
    """Elenco di (chiave, titolo, espressione), con gli attributi del modello."""
    def __init__(self, righe, **attr):
        super().__init__(righe)
        self.__dict__.update(attr)


def cartella_utente() -> Path:
    return Path(os.environ.get("BISSO_MODELLI") or Path.home() / ".bisso" / "modelli")


def _leggi(p: Path, origine: str) -> dict | None:
    try:
        m = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    m.setdefault("id", p.stem)
    m["origine"] = origine
    m["percorso"] = str(p)
    return m


def normalizza(m: dict) -> dict:
    """Completa sezioni ed elementi l'uno dall'altro (o dalle parti), senza toccare quelli già presenti."""
    m = dict(m)
    if not m.get("sezioni"):
        if m.get("parti") and len(m["parti"]) >= 3:
            m["sezioni"] = [{"chiave": k, "titolo": k.replace("_", " ").capitalize(), "riconosci": rx} for k, rx in m["parti"].items()]
        elif m.get("elementi"):
            m["sezioni"] = [{"chiave": e.get("chiave") or e.get("id") or f"e{i + 1}", "titolo": e.get("titolo", ""),
                             "riconosci": "(?i)" + e["cerca"]} for i, e in enumerate(m["elementi"]) if e.get("cerca")]
        m["sezioni_ricavate"] = True
    if not m.get("elementi") and m.get("sezioni"):
        m["elementi"] = [{"chiave": s["chiave"], "titolo": s["titolo"], "cerca": s["riconosci"], "obbligo": "modello"}
                         for s in m["sezioni"]]
        m["elementi_ricavati"] = True
    m.setdefault("nome", m.get("titolo") or m.get("id"))
    return m


def importa(percorso: str | Path, ident: str | None = None, categoria: str = "altro") -> Path:
    """Uno schema di fascicolo (o un modello di un collega) nella libreria dell'utente.

    I percorsi dei documenti del caso (documento, precedente, fonti_file) non entrano nel modello: sono del caso,
    non dello schema, e possono essere riservati."""
    d = json.loads(Path(percorso).expanduser().read_text(encoding="utf-8"))
    for k in ("documento", "precedente", "fonti_file", "origine", "percorso"):
        d.pop(k, None)
    d["nome"] = d.get("nome") or d.get("titolo") or Path(percorso).stem
    d["id"] = ident or d.get("id") or _slug(d["nome"])
    d.setdefault("categoria", categoria)
    d.setdefault("dominio", "pa")
    d.setdefault("estrazione", "forma")
    n = normalizza(d)
    d["sezioni"] = n["sezioni"]
    return salva(d)


def elenco() -> dict[str, dict]:
    """Tutti i modelli disponibili, per id (quelli dell'utente sostituiscono quelli distribuiti)."""
    out = {}
    for cart, origine in ((_INTERNI, "distribuito"), (cartella_utente(), "utente")):
        if cart.is_dir():
            for p in sorted(cart.glob("*.json")):
                m = _leggi(p, origine)
                if m and (m.get("sezioni") or m.get("parti") or m.get("elementi")):
                    m = normalizza(m)
                    out[m["id"]] = m
    return out


def sezioni(m: dict) -> Sezioni:
    return Sezioni([(s["chiave"], s["titolo"], s["riconosci"]) for s in m["sezioni"]],
                   id=m.get("id"), nome=m.get("nome", m.get("id")), estrazione=m.get("estrazione", "numerata"),
                   famiglia=m.get("famiglia"))


def carica(ident: str) -> Sezioni:
    m = elenco().get(ident)
    if not m:
        raise KeyError(f"modello «{ident}» non trovato: disponibili {', '.join(elenco())}")
    return sezioni(m)


def gruppo(ident: str) -> dict[str, Sezioni]:
    """Il modello e quelli della sua famiglia, nella forma che si passa a `scheletro.estrai`: {nome: sezioni}.

    `ident` può essere l'id di un modello («anac-2017») o il nome di una famiglia («ANAC bando tipo»).
    """
    tutti = elenco()
    if ident in tutti:
        m = tutti[ident]
        return {m.get("nome", ident): sezioni(m)}
    fam = {m.get("nome", k): sezioni(m) for k, m in tutti.items() if m.get("famiglia") == ident}
    if not fam:
        raise KeyError(f"nessun modello o famiglia «{ident}»")
    return fam


def famiglie() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    for k, m in elenco().items():
        if m.get("famiglia"):
            out.setdefault(m["famiglia"], []).append(k)
    return out


def _slug(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:48] or "modello"


def valida(m: dict) -> list[str]:
    """Errori che impediscono di usare il modello (lista vuota se è valido)."""
    err = []
    if not str(m.get("nome", "")).strip():
        err.append("manca il nome")
    sez = m.get("sezioni") or []
    if len(sez) < 3:
        err.append("servono almeno tre sezioni (sono i punti omologhi della morfometria)")
    viste = set()
    for i, s in enumerate(sez, 1):
        k = str(s.get("chiave", "")).strip()
        if not k:
            err.append(f"sezione {i}: manca la chiave")
        elif k in viste:
            err.append(f"sezione {i}: chiave «{k}» ripetuta")
        viste.add(k)
        if not str(s.get("titolo", "")).strip():
            err.append(f"sezione {i}: manca il titolo")
        try:
            if not str(s.get("riconosci", "")).strip():
                raise re.error("vuota")
            re.compile(s["riconosci"])
        except re.error as x:
            err.append(f"sezione {i} ({k}): espressione non valida ({x})")
    if m.get("estrazione", "numerata") not in ("numerata", "forma"):
        err.append("estrazione: «numerata» oppure «forma»")
    return err


def salva(m: dict) -> Path:
    """Scrive il modello nella cartella dell'utente; i modelli distribuiti non si sovrascrivono."""
    err = valida(m)
    if err:
        raise ValueError("; ".join(err))
    m = {k: v for k, v in m.items() if k not in ("origine", "percorso", "sezioni_ricavate")}
    if m.pop("elementi_ricavati", False):
        m.pop("elementi", None)            # ricavati dalle sezioni: non si salvano, si ricavano di nuovo
    m["id"] = _slug(m.get("id") or m["nome"])
    m.setdefault("dominio", "pa")
    m.setdefault("categoria", "altro")
    m.setdefault("estrazione", "numerata")
    cart = cartella_utente()
    cart.mkdir(parents=True, exist_ok=True)
    p = cart / f"{m['id']}.json"
    p.write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p


def espressione(titolo: str) -> str:
    """Un'espressione di partenza per riconoscere un titolo: le due o tre parole più distintive, in maiuscolo.

    È solo un punto di partenza: l'editor mostra subito quanti documenti la riconoscono, e si corregge a mano.
    """
    import unicodedata
    t = unicodedata.normalize("NFKD", re.sub(r"[’'`]", " ", titolo)).encode("ascii", "ignore").decode().upper()
    t = re.sub(r"^(?:[\s\d.)\-–:]+|[IVX]{1,4}[.)]\s*)+", "", t)
    vuote = {"DI", "DEL", "DELLA", "DEI", "DEGLI", "DELLE", "E", "ED", "A", "AL", "ALLA", "AI", "DA", "IN", "NEL", "NELLA",
             "PER", "CON", "SU", "IL", "LO", "LA", "I", "GLI", "LE", "UN", "UNA", "O", "ART", "SEZIONE", "SOTTOSEZIONE", "PARTE", "CAPO", "CAPITOLO"}
    parole = [p for p in re.findall(r"[A-Z]{3,}", t) if p not in vuote][:3]
    if not parole:
        return re.escape(t.strip()[:30]) or "(?!)"
    radici = [re.escape(p[:max(5, len(p) - 2)]) for p in parole]
    return r"\b" + r"\w*\W+(?:\w+\W+){0,2}?".join(radici)
