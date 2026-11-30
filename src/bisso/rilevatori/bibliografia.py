"""Bibliografia: ogni DOI citato esiste? È stato ritrattato o ha un'espressione di preoccupazione?

Verso Crossref esce solo il DOI. La risposta resta in cache con la data di consultazione.
"""
from __future__ import annotations

import re

from ..modello import Citazione, Rilievo

_DOI = re.compile(r"\b10\.\d{4,9}/[^\s\"<>,;)\]]+")


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    if fonti is None:
        return []
    out, visti = [], set()
    for k, d in docs.items():
        for p in d.pagine:
            for m in _DOI.finditer(p):
                doi = m.group(0).rstrip(".")
                if doi.lower() in visti:
                    continue
                visti.add(doi.lower())
                r = fonti.doi(doi)
                if r.get("stato") in ("offline", "errore"):
                    continue
                nota = f"Crossref, consultato {r.get('consultata', 'n.d.')}"
                if not r["esiste"]:
                    out.append(Rilievo(id=f"BI{len(out) + 1}", tipo="citazionale", gravita="alta",
                                       titolo=f"{k}: DOI inesistente", spiegazione=f"Il DOI {doi} non risulta registrato.",
                                       citazioni=[Citazione(k, doi)], origine="rilevatore:bibliografia", nota_esterna=nota))
                elif r.get("ritrattato") or r.get("preoccupazione"):
                    cosa = "ritrattato" if r.get("ritrattato") else "oggetto di un'espressione di preoccupazione"
                    fonte_n = ", ".join(sorted({a.get('fonte') or 'n.d.' for a in r.get('aggiornamenti', [])}))
                    out.append(Rilievo(id=f"BI{len(out) + 1}", tipo="citazionale", gravita="alta" if r.get("ritrattato") else "media",
                                       titolo=f"{k}: lavoro citato {cosa}",
                                       spiegazione=f"«{r.get('titolo', '')}» ({doi}) risulta {cosa} (fonte della notizia: {fonte_n}).",
                                       citazioni=[Citazione(k, doi)], origine="rilevatore:bibliografia", nota_esterna=nota))
    return out
