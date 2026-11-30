"""Nomi propri scritti in modi diversi nel fascicolo: «Marimar» undici volte, «Mariamr» una.

In un verbale, un contratto o un'offerta, il nome di una ditta, di un ente o di una persona scritto male non è un
refuso innocuo: può rendere l'atto ambiguo. Il rilevatore confronta i nomi propri (parole con l'iniziale maiuscola,
almeno sei lettere) di tutti i documenti e segnala la variante rara di un nome frequente quando:
  - le due forme hanno le stesse lettere in ordine diverso (Marimar/Mariamr, Patti/Ptati).
Le varianti per una lettera aggiunta, tolta o sostituita restano fuori: nei collaudi erano quasi sempre parole
diverse (Compliment/Compliments, Ministro/Ministero, Italian/Italia).
La forma frequente deve comparire almeno tre volte, la rara al massimo due. È un rilievo «da verificare».
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from ..modello import Citazione, Rilievo
from ._testo import frammento

_NOME = re.compile(r"(?<![\w’'])([A-ZÀ-Ý](?:[a-zà-ÿ]{5,}|[A-ZÀ-Ý]{5,}))(?![\w’'])")


def _dl1(a: str, b: str) -> bool:
    """Distanza di Damerau-Levenshtein pari a 1 (una modifica o uno scambio di lettere vicine)."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        if len(diff) == 1:
            return True
        return len(diff) == 2 and diff[1] == diff[0] + 1 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]]
    corto, lungo = (a, b) if len(a) < len(b) else (b, a)
    return any(lungo[:i] + lungo[i + 1:] == corto for i in range(len(lungo)))


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    from ..ingest import linguaggio
    docs = {k: d for k, d in docs.items()
            if not linguaggio(d.percorso) or d.percorso.suffix.lower() in (".md", ".txt", ".tex", ".rmd", ".qmd")}
    conta, dove = Counter(), defaultdict(list)
    minuscole = set()
    for k, d in docs.items():
        t = d.testo
        # le parole minuscole contano come parole comuni, ma non dentro indirizzi web e di posta (esempio.it)
        pulito = re.sub(r"\S+@\S+|https?://\S+|www\.\S+|\b[\w-]+\.(?:it|com|eu|org|net|gov|edu)\b\S*", " ", t)
        minuscole |= set(re.findall(r"(?<![\w’'])[a-zà-ÿ]{6,}", pulito))
        for m in _NOME.finditer(t):
            n = m.group(1).capitalize()            # MARIMAR e Marimar sono lo stesso nome
            conta[n] += 1
            if len(dove[n]) < 3:
                dove[n].append((k, m.start(), m.end()))
    out, visti = [], set()
    nomi = [n for n in conta if n.lower() not in minuscole]
    frequenti = [n for n in nomi if conta[n] >= 3]
    rari = [n for n in nomi if conta[n] <= 2]
    for r in rari:
        for f in frequenti:
            if r in visti:
                break
            anagramma = len(r) >= 6 and sorted(r.lower()) == sorted(f.lower()) and r != f
            # solo scambi di lettere: una lettera in più o in meno è troppo spesso un'altra parola
            # (Compliment/Compliments, Ministro/Ministero, Italian/Italia)
            vicino = len(r) == len(f) and _dl1(r.lower(), f.lower()) and sum(x != y for x, y in zip(r, f)) == 2
            if not (anagramma or vicino):
                continue
            visti.add(r)
            k, a, b = dove[r][0]
            kf, af, bf = dove[f][0]
            testo_r = next(d for kk, d in docs.items() if kk == k).testo
            testo_f = next(d for kk, d in docs.items() if kk == kf).testo
            out.append(Rilievo(
                id=f"NM{len(out) + 1}", tipo="terminologica", gravita="bassa", certezza="da verificare",
                titolo=f"{k}: «{r}» ({conta[r]} volta/e) è probabilmente «{f}» ({conta[f]} volte nel fascicolo)",
                spiegazione=f"Il nome «{r}» compare {conta[r]} volta/e, «{f}» {conta[f]} volte; le due forme "
                            f"{'hanno le stesse lettere in ordine diverso' if anagramma else 'differiscono per una lettera'}. "
                            f"Se si tratta dello stesso soggetto, l'atto riporta il nome in modo errato.",
                citazioni=[Citazione(k, frammento(testo_r, a, b)), Citazione(kf, frammento(testo_f, af, bf))],
                origine="rilevatore:nomi"))
    return out
