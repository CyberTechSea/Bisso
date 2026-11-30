"""Importi incoerenti: la stessa voce compare con importi diversi nello stesso documento, o in documenti
dello stesso gruppo (campo "gruppo" nel caso: per esempio gli atti di uno stesso ente).

Offerte di fornitori diversi non si confrontano: importi diversi lì sono normali, non incoerenze.
La voce è riconosciuta dalle ultime parole di contenuto che precedono l'importo sulla stessa riga.
È un rilevatore euristico: i suoi rilievi sono «da verificare» e non diventano mai critici da soli.
"""
from __future__ import annotations

import re
from collections import defaultdict

from ..modello import Citazione, Rilievo

_IMPORTO = re.compile(r"(?:€\s*)?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?\s*(?:€|euro\b)|€\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?",
                      re.IGNORECASE)
_STOP = set("""il lo la i gli le un una uno di a da in con su per tra fra del della dei delle dello degli al alla ai alle
nel nella nei nelle e o ed che non è sono come anche ogni annuo annua anno totale euro iva esclusa inclusa importo
importi costo costi pari canone circa oltre fino the of and to for""".split())
_PAROLA = re.compile(r"[a-zàèéìòù]{3,}", re.IGNORECASE)


def _valore(m) -> float:
    intero, cent = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
    return float(intero.replace(".", "")) + (int(cent) / 100 if cent else 0)


def _chiave(prima: str, n=2) -> tuple[str, ...]:
    parole = [w.lower() for w in _PAROLA.findall(prima) if w.lower() not in _STOP]
    return tuple(parole[-n:])


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    voci = defaultdict(list)
    gruppo = lambda k: ((caso.documenti.get(k, {}) if caso else {}).get("gruppo") or k)
    for k, d in docs.items():
        for p in d.pagine:
            for riga in p.splitlines():
                if re.search(r"\S\s{3,}\S.*\s{3,}\S", riga):
                    continue                        # riga di tabella a più colonne
                trovati = list(_IMPORTO.finditer(riga))
                if len(trovati) != 1:          # righe di tabella con più colonne (annuo/mensile, unitario/totale)
                    continue
                for m in trovati:
                    ch = _chiave(riga[:m.start()], 3)
                    if len(ch) < 3:
                        continue
                    inizio = max(0, riga.rfind(" ", 0, max(0, m.start() - 40)) + 1)
                    voci[(gruppo(k), ch)].append((k, _valore(m), riga[inizio:m.end()].strip()))
    out = []
    for (_, ch), occ in voci.items():
        valori = {v for _, v, _ in occ}
        if len(valori) < 2 or len({k for k, _, _ in occ}) < 2:
            continue        # nello stesso documento la stessa voce con importi diversi è quasi sempre una tabella per voci
        # una citazione per valore diverso, al massimo tre
        scelte, visti = [], set()
        for k, v, s in occ:
            if v not in visti:
                visti.add(v)
                scelte.append((k, v, s))
        scelte = scelte[:3]
        elenco = "; ".join(f"{k}: {v:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".") for k, v, _ in scelte)
        out.append(Rilievo(
            id=f"IM{len(out) + 1}", tipo="numerica", gravita="media",
            titolo=f"{scelte[0][0]}: la voce «{' '.join(ch)}» compare con importi diversi",
            spiegazione=f"La stessa voce compare con importi diversi ({elenco}). Può essere un errore o due grandezze "
                        f"diverse con lo stesso nome: da controllare.",
            citazioni=[Citazione(k, s) for k, _, s in scelte], origine="rilevatore:importi", certezza="da verificare"))
    return out
