"""Registro delle modifiche tra versioni: frase per frase, che cosa è stato aggiunto, tolto, cambiato.

Non produce rilievi da solo: produce la prova su cui si verificano le affermazioni di chi commenta le
versioni («non è stato modificato nulla», «è stata introdotta una frase nuova»). Il registro va nella
traccia (eventi «modifica») e nel report.
"""
from __future__ import annotations

import difflib
import re

from .. import trace

REGISTRO: list[dict] = []


def _frasi(t: str) -> list[str]:
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"\.{4,}\s*\d*", " ", t)                 # puntini dell'indice
    return [x.strip() for x in re.split(r"(?<=[.;:])\s+(?=[A-Z0-9«“\"(])", t) if len(x.strip()) > 25]


def confronta(vecchio, nuovo) -> list[dict]:
    a, b = _frasi(vecchio.testo), _frasi(nuovo.testo)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        va, vb = a[i1:i2], b[j1:j2]
        if op == "replace" and len(va) == len(vb):
            for x, y in zip(va, vb):
                r = difflib.SequenceMatcher(None, x, y).ratio()
                out.append({"tipo": "modificata" if r > 0.6 else "sostituita", "prima": x, "dopo": y,
                            "somiglianza": round(r, 3)})
        else:
            out += [{"tipo": "tolta", "prima": x, "dopo": ""} for x in va]
            out += [{"tipo": "aggiunta", "prima": "", "dopo": y} for y in vb]
    return out


def rileva(docs, caso=None, fonti=None):
    REGISTRO.clear()
    if caso is None:
        return []
    for k, meta in caso.documenti.items():
        di = meta.get("versione_di")
        if meta.get("ruolo") == "versione_precedente" and di in docs and k in docs:
            mod = confronta(docs[k], docs[di])
            for x in mod:
                trace.evento("modifica", da=k, a=di, cambio=x["tipo"], prima=x["prima"], dopo=x["dopo"])
            REGISTRO.append({"da": k, "a": di, "modifiche": mod})
    return []
