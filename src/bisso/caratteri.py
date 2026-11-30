"""Matrice dei caratteri di un corpus di documenti, per parsimonia e verosimiglianza.

Quattro famiglie di caratteri binari:

- **blocco**: un passaggio di testo condiviso da un sottoinsieme di documenti. Gli 8-grammi di parole con lo
  stesso insieme di documenti che si susseguono nel testo sono fusi in un solo carattere, perché un paragrafo
  copiato è un solo evento: contarne gli 8-grammi gonfierebbe il bootstrap. Si tengono i blocchi presenti in
  almeno 2 documenti e assenti in almeno 2 (informativi per la parsimonia);
- **sezione**: presenza o assenza di ciascuna sezione omologa del modello;
- **ordine**: per ogni coppia di sezioni consecutive nel modello, 0 se nel documento sono nell'ordine del modello,
  1 se invertite, ? se una manca;
- **difetto**: presenza di un difetto di struttura (salto o doppione di numerazione, numerazione implicita).

I modelli ufficiali entrano come taxa esterni: hanno lo stato del modello per sezioni e ordine, ? per i blocchi
(il loro testo non è nel corpus) e 0 per i difetti. L'albero si radica sul modello più antico.
"""
from __future__ import annotations

import re
from collections import defaultdict

import numpy as np

from .filogenesi import Matrice
from .scheletro import MODELLI, Scheletro, estrai

_PAROLA = re.compile(r"[a-zà-ù]{2,}")


def blocchi(testi: dict[str, str], n: int = 8, min_doc: int = 2, buco: int = 3, min_lung: int = 2):
    """Caratteri «blocco»: (insieme di documenti, numero di blocchi contigui distinti, un estratto)."""
    ids = list(testi)
    pos: dict[int, list[tuple[int, int]]] = defaultdict(list)      # hash → [(doc, posizione)]
    parole = {}
    for d, k in enumerate(ids):
        p = _PAROLA.findall(testi[k].lower())
        parole[d] = p
        visti = set()
        for i in range(len(p) - n + 1):
            h = hash(" ".join(p[i:i + n]))
            if h in visti:
                continue
            visti.add(h)
            pos[h].append((d, i))
    tot = len(ids)
    insiemi = {}
    for h, occ in pos.items():
        docs = frozenset(d for d, _ in occ)
        if min_doc <= len(docs) <= tot - 2:
            insiemi[h] = docs
    # corse contigue con lo stesso insieme, lette nel primo documento che ha quell'insieme
    corse: dict[frozenset, list[tuple[int, int, int]]] = defaultdict(list)    # insieme → [(doc, inizio, fine)]
    for d in range(tot):
        p = parole[d]
        attuale, inizio, ultimo = None, 0, -10
        for i in range(len(p) - n + 1):
            h = hash(" ".join(p[i:i + n]))
            s = insiemi.get(h)
            if s is None or min(s) != d:
                continue
            if s == attuale and i - ultimo <= buco:
                ultimo = i
                continue
            if attuale is not None and ultimo - inizio + 1 >= min_lung:
                corse[attuale].append((d, inizio, ultimo + n))
            attuale, inizio, ultimo = s, i, i
        if attuale is not None and ultimo - inizio + 1 >= min_lung:
            corse[attuale].append((d, inizio, ultimo + n))
    out = []
    for s, cc in corse.items():
        d, a, b = max(cc, key=lambda x: x[2] - x[1])
        out.append((s, len(cc), " ".join(parole[d][a:min(b, a + 30)]), (d, a)))
    return ids, out


def matrice(testi: dict[str, str], modelli: dict | None = None, esterni: bool = True, min_sezioni: int = 6,
            scheletri: dict[str, Scheletro] | None = None) -> tuple[Matrice, dict]:
    modelli = modelli or MODELLI
    sks = scheletri or {k: estrai(k, t, modelli) for k, t in testi.items()}
    ids = [k for k in testi if len(sks[k].sezioni) >= min_sezioni]       # fuori i documenti che non si leggono
    ids_b, bl = blocchi({k: testi[k] for k in ids})
    colonne, nomi, tipi, pesi = [], [], [], []
    nt = len(ids) + (len(modelli) if esterni else 0)

    def col():
        return np.full(nt, -1, dtype=np.int8)

    posizioni = []
    for s, peso, estratto, pos in bl:
        c = col()
        c[:len(ids)] = 0
        for d in s:
            c[d] = 1
        colonne.append(c)
        nomi.append("blocco: " + estratto[:60])
        tipi.append("blocco")
        pesi.append(float(peso))
        posizioni.append((int(pos[0]), int(pos[1])))
    # sezioni: unione dei modelli
    chiavi = []
    for m in modelli.values():
        for k, _, _ in m:
            if k not in chiavi:
                chiavi.append(k)
    for k in chiavi:
        c = col()
        for i, d in enumerate(ids):
            c[i] = int(k in sks[d].presenti)
        if esterni:
            for j, m in enumerate(modelli.values()):
                c[len(ids) + j] = int(any(k == x for x, _, _ in m))
        colonne.append(c)
        nomi.append(f"sezione: {k}")
        tipi.append("sezione")
        pesi.append(1.0)
    # ordine: coppie consecutive in ciascun modello (senza duplicati)
    coppie = []
    for m in modelli.values():
        ks = [k for k, _, _ in m]
        for a, b in zip(ks, ks[1:]):
            if (a, b) not in coppie:
                coppie.append((a, b))
    for a, b in coppie:
        c = col()
        for i, d in enumerate(ids):
            p = sks[d].presenti
            if a in p and b in p:
                c[i] = int(p[a].inizio > p[b].inizio)
        if esterni:
            for j, m in enumerate(modelli.values()):
                ks = [k for k, _, _ in m]
                if a in ks and b in ks:
                    c[len(ids) + j] = int(ks.index(a) > ks.index(b))
        colonne.append(c)
        nomi.append(f"ordine: {a} prima di {b}")
        tipi.append("ordine")
        pesi.append(1.0)
    for tipo in ("salto di numerazione", "numero ripetuto", "numerazione implicita"):
        c = col()
        for i, d in enumerate(ids):
            c[i] = int(any(x["tipo"] == tipo for x in sks[d].anomalie))
        if esterni:
            c[len(ids):] = 0
        colonne.append(c)
        nomi.append(f"difetto: {tipo}")
        tipi.append("difetto")
        pesi.append(1.0)
    taxa = list(ids) + ([f"[{n}]" for n in modelli] if esterni else [])
    M = Matrice(taxa, np.stack(colonne, 1), nomi, tipi, np.array(pesi))
    M.posizioni = posizioni + [None] * (len(tipi) - len(posizioni))
    info = {"documenti": len(ids), "esclusi": [k for k in testi if k not in ids],
            "caratteri": {t: int(sum(p for p, tt in zip(pesi, tipi) if tt == t)) for t in ("blocco", "sezione", "ordine", "difetto")},
            "colonne": {t: tipi.count(t) for t in ("blocco", "sezione", "ordine", "difetto")},
            "esterni": [f"[{n}]" for n in modelli] if esterni else [], "modello_doc": {d: sks[d].modello for d in ids}}
    return M, info
