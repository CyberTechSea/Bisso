"""Statistiche riportate: p-value ricalcolati (logica statcheck) e test GRIM sulle medie."""
from __future__ import annotations

import re

from ..modello import Citazione, Rilievo
from ..statistica import estrai_test, grim, ricalcolo_p

_MEDIA_N = re.compile(r"M\s*=\s*(\d+\.\d+)[^()\n]{0,40}?\bn\s*=\s*(\d+)")


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    out = []
    for k, d in docs.items():
        for p in d.pagine:
            for t in estrai_test(p):
                ricalcolo_p(t)
                if t.coerente:
                    continue
                out.append(Rilievo(
                    id=f"ST{len(out) + 1}", tipo="statistica", gravita="alta" if t.errore_decisivo else "media",
                    titolo=f"{k}: p-value incompatibile con la statistica riportata",
                    spiegazione=(f"Con la statistica riportata («{t.testo.split(',')[0]}») il p-value ricalcolato è tra "
                                 f"{t.p_min:.4f} e {t.p_max:.4f} (arrotondamento compreso), non {t.confronto} {t.p_riportato}."
                                 + (" La conclusione a α = 0,05 si ribalta." if t.errore_decisivo else "")),
                    citazioni=[Citazione(k, t.testo)], origine="rilevatore:statistiche"))
            for m in _MEDIA_N.finditer(p):
                g = grim(m.group(1), int(m.group(2)))
                if g["applicabile"] and g["possibile"] is False:
                    out.append(Rilievo(
                        id=f"ST{len(out) + 1}", tipo="statistica", gravita="media",
                        titolo=f"{k}: media {g['media']} impossibile con n = {g['n']} (test GRIM)",
                        spiegazione=(f"Nessuna somma di {g['n']} valori interi divisa per {g['n']} dà {g['media']} con "
                                     f"questi decimali. Vale solo se i dati sono interi (conteggi, scale a punti): da chiedere agli autori."),
                        citazioni=[Citazione(k, m.group(0))], origine="rilevatore:statistiche", certezza="da verificare"))
    return out
