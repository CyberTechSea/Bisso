"""Matrice di tracciabilità: requisiti × documenti, con lo stato di ogni cella e la prova cliccabile.

Stati: coperto (citazione trovata), non trovato (nessuna delle formulazioni attese), contraddetto
(un rilievo verificato di tipo contraddizione o numerica tocca quel requisito in quel documento).
Un requisito obbligatorio non trovato genera un rilievo di copertura, critico.
"""
from __future__ import annotations

from . import trace
from .modello import Assenza, Citazione, Rilievo
from .verifica import Impostazioni, cerca


def matrice(requisiti: list[dict], docs, rilievi: list[Rilievo], imp: Impostazioni):
    celle, nuovi = {}, []
    for q in requisiti:
        livello = Impostazioni(q.get("livello", imp.livello), q.get("soglia", imp.soglia), imp.ancore_numeriche)
        for d in q["documenti"]:
            cella = {"stato": "non trovato", "citazione": None}
            for frase in q["cerca"]:
                c = cerca(Citazione(d, frase), docs, livello, tag=f"REQ:{q['id']}")
                if c.trovata:
                    cella = {"stato": "coperto", "citazione": c}
                    break
            for r in rilievi:
                if (r.verificato and r.tipo in ("contraddizione", "numerica") and q["id"] in r.requisiti
                        and any(c.doc == d for c in r.citazioni)):
                    cella = {"stato": "contraddetto", "citazione": cella["citazione"], "rilievo": r.id}
            celle[(q["id"], d)] = cella
            trace.evento("requisito", id=q["id"], titolo=q["titolo"], doc=d, stato=cella["stato"],
                         obbligatorio=q.get("obbligatorio", True))
            if cella["stato"] == "non trovato":
                nuovi.append(Rilievo(
                    id=f"RQ-{q['id']}-{d}", tipo="copertura", gravita="alta" if q.get("obbligatorio", True) else "bassa",
                    titolo=f"{d}: requisito «{q['titolo']}» non trovato",
                    spiegazione=f"Nessuna delle formulazioni attese compare in {d}: " + "; ".join(f"«{f}»" for f in q["cerca"]) +
                                ". «Non trovato» non vuol dire «assente»: va letto.",
                    assenze=[Assenza(d, f) for f in q["cerca"]], origine="rilevatore:tracciabilita",
                    obbligatorio=q.get("obbligatorio", True), requisiti=[q["id"]]))
    return celle, nuovi


def matrice_documenti(docs, rilievi: list[Rilievo]) -> dict[tuple[str, str], list[str]]:
    """Coppie di documenti collegate da rilievi verificati (quali rilievi le collegano)."""
    m = {}
    for r in rilievi:
        if not r.verificato:
            continue
        ds = sorted({c.doc for c in r.citazioni} | {a.doc for a in r.assenze})
        for i, a in enumerate(ds):
            for b in ds[i:]:
                m.setdefault((a, b), []).append(r.id)
    return m
