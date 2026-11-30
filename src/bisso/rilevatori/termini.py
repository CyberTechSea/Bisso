"""Date e termini: un termine fissato prima che il contratto sia stipulato; date dichiarate in un documento
che non coincidono con le firme digitali di un altro; consegne successive a un termine.

Le firme digitali stampate nei PDF («GG.MM.AAAA hh:mm:ss GMT») sono le date più affidabili del fascicolo.
"""
from __future__ import annotations

import re
from datetime import date

from ..modello import Citazione, Rilievo
from ._testo import date_in, esatto, frase

_FIRMA = re.compile(r"(\d{2})\.(\d{2})\.(\d{4})\s+(\d{2}):(\d{2}):(\d{2})\s*GMT")
_TERMINE = re.compile(r"termine[^.]{0,120}?(?:fissat[oa]|entro|scadenza)\s+(?:al|il|entro il)?\s*", re.I)
_DICHIARA_FIRMA = re.compile(r"(?:contro)?firmat[oa]|sottoscritt[oa]", re.I)


def _firme(d):
    out = []
    for ip, p in enumerate(d.pagine, 1):
        for m in _FIRMA.finditer(p):
            g, me, a = int(m.group(1)), int(m.group(2)), int(m.group(3))
            out.append((date(a, me, g), ip, m))
    return out


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    out: list[Rilievo] = []
    firme = {k: _firme(d) for k, d in docs.items()}
    for k, d in docs.items():
        if not firme[k]:
            continue
        stipula, ipf, mf = max(firme[k], key=lambda x: x[0])
        pf = d.pagine[ipf - 1]
        # 1. termini anteriori alla stipula
        for ip, p in enumerate(d.pagine, 1):
            for m in _TERMINE.finditer(p):
                dd = date_in(p[m.end():m.end() + 30])
                if not dd or dd[0][1] > 3:
                    continue
                scad = dd[0][0]
                if scad < stipula:
                    s, e = m.start(), m.end() + dd[0][2]
                    out.append(Rilievo(
                        id=f"DT{len(out) + 1}", tipo="clausola", gravita="media",
                        titolo=f"{k}: termine al {scad:%d/%m/%Y}, anteriore all'ultima firma ({stipula:%d/%m/%Y})",
                        spiegazione="Il documento fissa un termine che scade prima che l'atto sia perfezionato dall'ultima "
                                    "firma digitale: al momento della stipula il termine era già decorso.",
                        citazioni=[Citazione(k, esatto(p, s, e)), Citazione(k, esatto(pf, mf.start(), mf.end()))],
                        origine="rilevatore:termini"))
    # 2. date di firma dichiarate altrove
    for k, d in docs.items():
        for ip, p in enumerate(d.pagine, 1):
            for m in _DICHIARA_FIRMA.finditer(p):
                dd = date_in(p[m.end():m.end() + 140])
                if not dd:
                    continue
                dich, a0, b0, _ = dd[0]
                for k2, fs in firme.items():
                    if k2 == k or not fs:
                        continue
                    date_firme = {f[0] for f in fs}
                    if dich in date_firme or not any(abs((dich - f).days) <= 3 for f in date_firme):
                        continue
                    vicina = min(fs, key=lambda f: abs((dich - f[0]).days))
                    p2 = docs[k2].pagine[vicina[1] - 1]
                    out.append(Rilievo(
                        id=f"DT{len(out) + 1}", tipo="contraddizione", gravita="media", certezza="da verificare",
                        titolo=f"{k} dichiara una firma del {dich:%d/%m/%Y}; in {k2} la firma digitale è del {vicina[0]:%d/%m/%Y}",
                        spiegazione="La data dichiarata non coincide con nessuna firma digitale del documento indicato. "
                                    "Verificare se si riferisce allo stesso atto.",
                        citazioni=[Citazione(k, esatto(p, m.start(), m.end() + b0)),
                                   Citazione(k2, esatto(p2, vicina[2].start(), vicina[2].end()))],
                        origine="rilevatore:termini"))
    return out
