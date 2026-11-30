"""Algoritmi di confronto tra una citazione e un documento, con livelli di rigore.

Ogni algoritmo restituisce un punteggio in [0, 1] e la posizione del tratto più simile.
Le stesse formule sono replicate in JavaScript nella regia (Rielabora): i test controllano che coincidano.

Livelli:
  identico      ricerca esatta sul testo originale (nessuna normalizzazione)
  normalizzato  ricerca esatta dopo normalizzazione (Unicode, apostrofi, spazi, sillabazione)
  tollerante    allineamento approssimato di Sellers (1980): distanza di modifica minima tra la citazione
                e qualunque sottostringa del testo; punteggio = 1 - distanza / lunghezza citazione
  parafrasi     indice di Jaccard tra gli insiemi di frammenti di k caratteri (k = 5) della citazione e di
                finestre di testo della stessa lunghezza, scorse a passo lunghezza/8
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np

from .ingest import normalizza

LIVELLI = {
    "identico": dict(algoritmo="esatto", soglia=1.0),
    "normalizzato": dict(algoritmo="normalizzato", soglia=1.0),
    "tollerante": dict(algoritmo="sellers", soglia=0.92),
    "parafrasi": dict(algoritmo="jaccard", soglia=0.55),
}


@dataclass
class Esito:
    punteggio: float
    inizio: int | None   # posizione nel testo confrontato (normalizzato, salvo "esatto")
    fine: int | None
    algoritmo: str
    ancora_numerica: bool = True     # vincoli di ancoraggio rispettati (numeri e negazioni)


_NUMERI = re.compile(r"\d+(?:[.,]\d+)*")


def numeri(s: str) -> list[str]:
    """Numeri presenti in una stringa normalizzata (cifre con separatori)."""
    return _NUMERI.findall(s)


def ancora_numerica(q_norm: str, t: str, inizio: int | None, fine: int | None, margine: int = 4) -> bool:
    """Vincolo delle ancore numeriche: ogni numero della citazione deve comparire identico nel tratto trovato.

    Senza questo vincolo un confronto tollerante accetterebbe "42.250" al posto di "42.350" (una sola cifra
    di differenza): il banco di prova a mutazioni mostra che è l'errore più pericoloso.
    """
    nq = numeri(q_norm)
    if not nq:
        return True
    if inizio is None:
        return False
    tratto = t[max(0, inizio - margine):(fine if fine is not None else inizio + len(q_norm)) + margine]
    nt = numeri(tratto)
    # i numeri della citazione devono comparire nello stesso ordine e di seguito (non basta che "ci siano")
    k = len(nq)
    return any(nt[i:i + k] == nq for i in range(len(nt) - k + 1))


_NEGAZIONI = re.compile(r"\b(non|nessun[oa]?|mai|senza|né|neppure|nemmeno|not|no|never|without|nor)\b")


def negazioni(s: str) -> list[str]:
    return _NEGAZIONI.findall(s)


def ancora_polarita(q_norm: str, t: str, inizio: int | None, fine: int | None, margine: int = 4) -> bool:
    """Vincolo di polarità: le negazioni della citazione e del tratto trovato devono coincidere.

    Il banco di prova mostra che i confronti tolleranti accettano una frase negata ("non garantisce")
    al posto di quella affermativa: una parola su venti cambia il senso, non la somiglianza.
    """
    if inizio is None:
        return False
    tratto = t[max(0, inizio - margine):(fine if fine is not None else inizio + len(q_norm))]
    return negazioni(q_norm) == negazioni(tratto)


def esatto(q: str, t: str) -> Esito:
    i = t.find(q)
    return Esito(1.0 if i >= 0 else 0.0, i if i >= 0 else None, i + len(q) if i >= 0 else None, "esatto")


def normalizzato(q: str, t: str) -> Esito:
    e = esatto(normalizza(q), t)
    e.algoritmo = "normalizzato"
    return e


def sellers(q: str, t: str) -> Esito:
    """Distanza di modifica semi-globale (inizio e fine liberi nel testo), vettorizzata per righe.

    Riga i: D[i][j] = min(D[i-1][j-1] + c, D[i-1][j] + 1, D[i][j-1] + 1).
    L'ultimo termine si risolve con un minimo cumulativo: D[i] = cummin(T - j) + j.
    """
    q = normalizza(q)
    m, n = len(q), len(t)
    if m == 0 or n == 0:
        return Esito(0.0, None, None, "sellers")
    tv = np.frombuffer(t.encode("utf-32-le"), dtype=np.uint32)
    idx = np.arange(n + 1)
    prev = np.zeros(n + 1, dtype=np.int64)  # riga 0: inizio libero
    for i in range(1, m + 1):
        c = (tv != ord(q[i - 1])).astype(np.int64)
        diag = prev[:-1] + c
        up = prev[1:] + 1
        T = np.empty(n + 1, dtype=np.int64)
        T[0] = i
        T[1:] = np.minimum(diag, up)
        prev = np.minimum.accumulate(T - idx) + idx
    j = int(np.argmin(prev))
    d = int(prev[j])
    # inizio: allineamento globale-locale sulla finestra che termina in j
    a = max(0, j - m - d)
    inizio = a + _miglior_inizio(q, t[a:j])
    return Esito(max(0.0, 1 - d / m), inizio, j, "sellers")


def _miglior_inizio(q: str, w: str) -> int:
    """Indice d'inizio in w del miglior allineamento di q che finisce alla fine di w."""
    qr, wr = q[::-1], w[::-1]
    m, n = len(qr), len(wr)
    prev = list(range(n + 1))  # inizio fissato (fine in w), fine libera (inizio in w)
    for i in range(1, m + 1):
        cur = [i] + [0] * n
        for k in range(1, n + 1):
            cur[k] = min(prev[k - 1] + (qr[i - 1] != wr[k - 1]), prev[k] + 1, cur[k - 1] + 1)
        prev = cur
    k = min(range(n + 1), key=lambda x: (prev[x], -x))
    return n - k


def _shingle(s: str, k: int = 5) -> set[str]:
    return {s[i:i + k] for i in range(max(1, len(s) - k + 1))}


def jaccard(q: str, t: str, k: int = 5) -> Esito:
    q = normalizza(q)
    m = len(q)
    if m < k or len(t) < k:
        return Esito(0.0, None, None, "jaccard")
    sq = _shingle(q, k)
    passo = max(1, m // 8)
    best, bi = 0.0, None
    for i in range(0, max(1, len(t) - m + 1), passo):
        sw = _shingle(t[i:i + m], k)
        j = len(sq & sw) / len(sq | sw)
        if j > best:
            best, bi = j, i
    return Esito(best, bi, None if bi is None else bi + m, "jaccard")


ALGORITMI = {"esatto": esatto, "normalizzato": normalizzato, "sellers": sellers, "jaccard": jaccard}


def confronta(citazione: str, testo_norm: str, testo_orig: str, livello: str = "normalizzato", soglia: float | None = None,
              ancore: bool = True):
    cfg = LIVELLI[livello]
    s = cfg["soglia"] if soglia is None else soglia
    alg = cfg["algoritmo"]
    # prima la via rapida: se la citazione c'è identica dopo normalizzazione, punteggio 1 per tutti i livelli tolleranti
    if alg in ("sellers", "jaccard"):
        e = normalizzato(citazione, testo_norm)
        if e.punteggio < 1.0:
            e = ALGORITMI[alg](citazione, testo_norm)
            qn = normalizza(citazione)
            e.ancora_numerica = (ancora_numerica(qn, testo_norm, e.inizio, e.fine)
                                 and ancora_polarita(qn, testo_norm, e.inizio, e.fine)) if ancore else True
        else:
            e.algoritmo = alg
    elif alg == "esatto":
        e = esatto(citazione, testo_orig)
    else:
        e = normalizzato(citazione, testo_norm)
    return e, e.punteggio >= s - 1e-9 and e.ancora_numerica, s
