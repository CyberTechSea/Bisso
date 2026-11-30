"""Codici amministrativi: CUP (15 caratteri) e CIG (10 caratteri) ben formati e uguali tra i documenti del fascicolo."""
from __future__ import annotations

import re

from ..modello import Citazione, Rilievo
from ._testo import esatto

_CUP = re.compile(r"\bCUP\s*[:.]?\s*([A-Z0-9]{3,20})\b")
_CIG = re.compile(r"\bCIG\s*[:.]?\s*((?=[A-Z0-9]*\d)[A-Z0-9]{3,14})\b")


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    from ..ingest import linguaggio
    docs = {k: d for k, d in docs.items()
            if not linguaggio(d.percorso) or d.percorso.suffix.lower() in (".md", ".txt", ".tex", ".rmd", ".qmd")}
    out, cup, visti = [], {}, set()
    for k, d in docs.items():
        for ip, p in enumerate(d.pagine, 1):
            for nome, rx, lun in (("CUP", _CUP, 15), ("CIG", _CIG, 10)):
                for m in rx.finditer(p):
                    v = m.group(1)
                    if nome == "CUP":
                        cup.setdefault(v, []).append((k, p, m))
                    if len(v) != lun and (k, nome, v) not in visti:
                        visti.add((k, nome, v))
                        out.append(Rilievo(
                            id=f"ID{len(out) + 1}", tipo="terminologica", gravita="media" if len(v) > 6 else "bassa",
                            certezza="alta" if len(v) > 6 else "da verificare",
                            titolo=f"{k}: {nome} «{v}» di {len(v)} caratteri (attesi {lun})",
                            spiegazione=f"Un {nome} ha {lun} caratteri." + (
                                " Un codice così corto è probabilmente un numero di pratica interno, non un " + nome + "."
                                if len(v) <= 6 else " Probabile cifra mancante o in più."),
                            citazioni=[Citazione(k, esatto(p, m.start(), m.end()))], origine="rilevatore:identificativi"))
    validi = [v for v in cup if len(v) == 15]
    for v, occ in cup.items():
        if len(v) == 15 or len(v) <= 6:
            continue
        simile = [w for w in validi if sum(a != b for a, b in zip(w, v)) <= 3 or v in w or
                  re.sub(r"0", "", v) == re.sub(r"0", "", w)]
        if simile:
            k, p, m = occ[0]
            k2, p2, m2 = cup[simile[0]][0]
            out.append(Rilievo(
                id=f"ID{len(out) + 1}", tipo="contraddizione", gravita="media",
                titolo=f"{k}: CUP «{v}» diverso da «{simile[0]}» degli altri documenti",
                spiegazione="Lo stesso progetto ha un solo CUP: le due forme differiscono di poche cifre.",
                citazioni=[Citazione(k, esatto(p, m.start(), m.end())), Citazione(k2, esatto(p2, m2.start(), m2.end()))],
                origine="rilevatore:identificativi"))
    return out
