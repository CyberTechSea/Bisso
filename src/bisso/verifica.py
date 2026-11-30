"""Verificatore deterministico: un rilievo passa solo se ogni citazione esiste nel documento indicato
(al livello di rigore scelto) e ogni assenza è confermata. Nessun modello linguistico qui dentro.
"""
from __future__ import annotations

import difflib
from dataclasses import dataclass

from . import trace
from .confronto import LIVELLI, confronta
from .ingest import Documento, normalizza
from .modello import Citazione, Rilievo


@dataclass
class Impostazioni:
    livello: str = "normalizzato"
    soglia: float | None = None
    ancore_numeriche: bool = True

    def __post_init__(self):
        if self.livello not in LIVELLI:
            raise ValueError(f"livello sconosciuto: {self.livello}")


def _quasi(q: str, pagina: str) -> str:
    n = len(q)
    if not n or len(pagina) < n:
        return ""
    best, best_r = "", 0.0
    for i in range(0, len(pagina) - n + 1, max(1, n // 4)):
        r = difflib.SequenceMatcher(None, q, pagina[i:i + n]).quick_ratio()
        if r > best_r:
            best_r, best = r, pagina[i:i + n]
    return best if best_r > 0.6 else ""


def cerca(c: Citazione, docs: dict[str, Documento], imp: Impostazioni, tag: str = "", margine: int = 90) -> Citazione:
    with trace.cronometro() as cr:
        _cerca(c, docs, imp, margine)
    d = docs.get(c.doc)
    off_glob = None
    if c.trovata and d is not None:
        off_glob = sum(len(p) + 1 for p in d.pagine_norm()[:c.pagina - 1]) + c.offset
    trace.evento("cerca", rif=tag, doc=c.doc, testo=c.testo, trovata=c.trovata, pagina=c.pagina, off=off_glob,
                 lun=len(normalizza(c.testo)), contesto=c.contesto, quasi=c.quasi[:160], us=cr.us,
                 algoritmo=c.algoritmo, punteggio=round(c.punteggio, 4), ancora=c.ancora_numerica, livello=imp.livello)
    return c


def _cerca(c: Citazione, docs, imp: Impostazioni, margine: int) -> None:
    d = docs.get(c.doc)
    if d is None:
        c.trovata, c.quasi = False, f"documento '{c.doc}' non presente nel fascicolo"
        return
    migliore = None
    for i, (pn, po) in enumerate(zip(d.pagine_norm(), d.pagine), start=1):
        e, ok, _ = confronta(c.testo, pn, po, imp.livello, imp.soglia, imp.ancore_numeriche)
        if migliore is None or (ok, e.punteggio) > (migliore[1], migliore[0].punteggio):
            migliore = (e, ok, i, pn)
        if ok and e.punteggio >= 1.0:
            break
    e, ok, pag, pn = migliore
    c.punteggio, c.algoritmo, c.ancora_numerica = e.punteggio, e.algoritmo, e.ancora_numerica
    q = normalizza(c.testo)
    if ok:
        c.trovata, c.pagina = True, pag
        c.offset = e.inizio if e.algoritmo != "esatto" else max(0, pn.find(q))
        fine = (e.fine if e.fine is not None else c.offset + len(q))
        a, b = max(0, c.offset - margine), min(len(pn), fine + margine)
        c.contesto = ("…" if a else "") + pn[a:b] + ("…" if b < len(pn) else "")
    else:
        c.trovata = False
        c.quasi = max((_quasi(q, p) for p in d.pagine_norm()), key=len, default="")


def verifica(rilievi: list[Rilievo], docs: dict[str, Documento], imp: Impostazioni) -> list[Rilievo]:
    for r in rilievi:
        trace.evento("rilievo", id=r.id, tipo_r=r.tipo, gravita=r.gravita, titolo=r.titolo, spiegazione=r.spiegazione,
                     fonte=r.fonte, origine=r.origine, obbligatorio=r.obbligatorio, nota=r.nota_esterna, certezza=r.certezza)
        for c in r.citazioni:
            cerca(c, docs, imp, tag=r.id)
        for a in r.assenze:
            d = docs.get(a.doc)
            with trace.cronometro() as cr:
                a.confermata = d is not None and normalizza(a.termine) not in normalizza(d.testo)
            trace.evento("assenza", rif=r.id, doc=a.doc, termine=a.termine, confermata=a.confermata, us=cr.us)
        for e in r.esterne:
            trace.evento("esterna", rif=r.id, fonte=e.fonte, identificativo=e.identificativo, esito=e.esito,
                         conferma=e.conferma, url=e.url, consultata=e.consultata, via=e.via)
        from .modello import TIPI
        altrove = (r.verificato and not r.principale and r.certezza == "alta" and r.obbligatorio
                   and TIPI.get(r.tipo, {}).get("critico", False))
        trace.evento("esito", id=r.id, verificato=r.verificato, critico=r.critico, critico_altrove=altrove,
                     principale=r.principale, fonte=r.fonte,
                     minimo=r.punteggio_minimo)
    return rilievi
