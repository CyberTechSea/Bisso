"""Confronto fra testi: dove passano i brani in comune fra due o più documenti dello stesso corpus.

Per ogni coppia di documenti vicini nell'ordine scelto si trovano i tratti di testo identici di almeno
`n` parole (greedy string tiling semplificato: per ogni posizione del primo testo il prolungamento più lungo
nel secondo, poi si salta oltre il tratto trovato), si fondono i tratti separati da pochissime parole e si
classifica ogni tratto rispetto allo scheletro:

  in sede       il tratto sta nella stessa sezione omologa nei due documenti (copia ordinata dal modello o dall'antenato)
  spostato      sta in sezioni omologhe diverse (testo riusato altrove: è il segnale più interessante)
  fuori modello almeno uno dei due capi cade fuori dalle sezioni riconosciute (premesse, allegati, tabelle)

Le posizioni sono frazioni della lunghezza del documento, come negli scheletri.
"""
from __future__ import annotations

import re
from bisect import bisect_right

_PAROLA = re.compile(r"[0-9a-zà-ÿ]+", re.I)


def _parole(testo: str):
    sp = [(m.start(), m.end()) for m in _PAROLA.finditer(testo)]
    return [testo[a:b].lower() for a, b in sp], sp


def tratti(a: str, b: str, n: int = 8, buco: int = 3, max_cand: int = 6) -> list[tuple[int, int, int, int]]:
    """Tratti comuni come (inizio_a, fine_a, inizio_b, fine_b) in indici di parola, fine esclusa."""
    A, _ = _parole(a) if isinstance(a, str) else a
    B, _ = _parole(b) if isinstance(b, str) else b
    if len(A) < n or len(B) < n:
        return []
    idx: dict[int, list[int]] = {}
    for j in range(len(B) - n + 1):
        h = hash(tuple(B[j:j + n]))
        lst = idx.setdefault(h, [])
        if len(lst) < max_cand:
            lst.append(j)
    out = []
    i = 0
    while i <= len(A) - n:
        cand = idx.get(hash(tuple(A[i:i + n])))
        if not cand:
            i += 1
            continue
        best, bj = 0, -1
        for j in cand:
            k = 0
            while i + k < len(A) and j + k < len(B) and A[i + k] == B[j + k]:
                k += 1
            if k > best:
                best, bj = k, j
        if best >= n:
            out.append((i, i + best, bj, bj + best))
            i += best
        else:
            i += 1
    # fusione: tratti consecutivi in entrambi i testi separati da al più `buco` parole
    fusi: list[list[int]] = []
    for t in out:
        if fusi and 0 <= t[0] - fusi[-1][1] <= buco and 0 <= t[2] - fusi[-1][3] <= buco:
            fusi[-1][1], fusi[-1][3] = t[1], t[3]
        else:
            fusi.append(list(t))
    return [tuple(f) for f in fusi]


def _sezione(sk, pos: int):
    """L'omologo della sezione che contiene il carattere `pos` (None fuori dalle sezioni riconosciute)."""
    if sk is None:
        return None
    ini = [s.inizio for s in sk.sezioni]
    i = bisect_right(ini, pos) - 1
    if i < 0:
        return None
    s = sk.sezioni[i]
    return s.omologo if s.fine is None or pos < s.fine else None


def confronta(testi: dict[str, str], ordine: list[str], scheletri: dict | None = None, n: int = 8,
              max_estratti: int = 12) -> dict:
    scheletri = scheletri or {}
    tok = {k: _parole(testi[k]) for k in ordine}
    docs = []
    for k in ordine:
        L = max(len(testi[k]), 1)
        sk = scheletri.get(k)
        docs.append({"id": k, "caratteri": len(testi[k]), "parole": len(tok[k][0]),
                     "sezioni": [{"omologo": s.omologo, "titolo": s.titolo[:80], "a": round(s.inizio / L, 5),
                                  "b": round((s.fine if s.fine is not None else L) / L, 5)} for s in (sk.sezioni if sk else [])]})
    coppie = []
    for x, y in zip(ordine, ordine[1:]):
        (Ax, spx), (Ay, spy) = tok[x], tok[y]
        Lx, Ly = max(len(testi[x]), 1), max(len(testi[y]), 1)
        cx = cy = 0
        conta = {"in sede": 0, "spostato": 0, "fuori modello": 0}
        righe = []
        for i0, i1, j0, j1 in tratti((Ax, spx), (Ay, spy), n=n):
            a0, a1 = spx[i0][0], spx[i1 - 1][1]
            b0, b1 = spy[j0][0], spy[j1 - 1][1]
            sa, sb = _sezione(scheletri.get(x), a0), _sezione(scheletri.get(y), b0)
            stato = "fuori modello" if sa is None or sb is None else ("in sede" if sa == sb else "spostato")
            conta[stato] += i1 - i0
            cx += i1 - i0
            cy += j1 - j0
            righe.append({"a": [round(a0 / Lx, 5), round(a1 / Lx, 5)], "b": [round(b0 / Ly, 5), round(b1 / Ly, 5)],
                          "parole": i1 - i0, "stato": stato, "sez_a": sa, "sez_b": sb, "_ca": (a0, a1)})
        lunghi = sorted(range(len(righe)), key=lambda r: -righe[r]["parole"])[:max_estratti]
        for r in lunghi:
            a0, a1 = righe[r]["_ca"]
            righe[r]["estratto"] = re.sub(r"\s+", " ", testi[x][a0:min(a1, a0 + 240)]).strip()
        for r in righe:
            del r["_ca"]
        tot = max(sum(conta.values()), 1)
        coppie.append({"da": x, "a": y, "tratti": righe,
                       "quota_da": round(cx / max(len(Ax), 1), 4), "quota_a": round(cy / max(len(Ay), 1), 4),
                       "parole_comuni": cx, "stati": {k: round(v / tot, 4) for k, v in conta.items()}})
    return {"documenti": docs, "coppie": coppie, "n": n}


def scelta_iniziale(M, massimo: int = 4) -> list[str]:
    """Documenti da mostrare all'inizio: la coppia che condivide più blocchi e i loro vicini più stretti."""
    import numpy as np
    blocchi = np.array([t == "blocco" for t in M.tipi])
    D = (M.dati[:, blocchi] == 1)
    X = D.astype(float) * np.asarray(M.pesi, float)[blocchi][None, :]
    taxa = [t for t in M.taxa if not t.startswith("[")]
    ix = [M.taxa.index(t) for t in taxa]
    X = X[ix]
    if len(taxa) < 2:
        return taxa
    inter = X @ D[ix].T.astype(float)
    tot = X.sum(1)
    S = inter / np.maximum(np.minimum(tot[:, None], tot[None, :]), 1)
    np.fill_diagonal(S, -1)
    i, j = np.unravel_index(int(np.argmax(S)), S.shape)
    scelti = [i, j]
    while len(scelti) < min(massimo, len(taxa)):
        resto = [k for k in range(len(taxa)) if k not in scelti]
        if not resto:
            break
        # aggiunge ai capi della catena il documento più simile al capo
        a, b = scelti[0], scelti[-1]
        ka = max(resto, key=lambda k: S[a, k])
        kb = max(resto, key=lambda k: S[b, k])
        if S[a, ka] >= S[b, kb]:
            scelti.insert(0, ka)
        else:
            scelti.append(kb)
    return [taxa[k] for k in scelti]


def _somiglianze(M):
    import numpy as np
    blocchi = np.array([t == "blocco" for t in M.tipi])
    D = (M.dati[:, blocchi] == 1)
    X = D.astype(float) * np.asarray(M.pesi, float)[blocchi][None, :]
    inter = X @ D.T.astype(float)
    tot = X.sum(1)
    S = inter / np.maximum(np.minimum(tot[:, None], tot[None, :]), 1)
    np.fill_diagonal(S, -1)
    return S


def vicini(M, ident: str, quanti: int = 5) -> list[tuple[str, float]]:
    """I documenti che condividono con `ident` più blocchi copiati (quota del più corto dei due), dal più vicino."""
    if ident not in M.taxa:
        return []
    S = _somiglianze(M)
    i = M.taxa.index(ident)
    ordine = sorted((j for j in range(len(M.taxa)) if j != i and not M.taxa[j].startswith("[")), key=lambda j: -S[i, j])
    return [(M.taxa[j], round(float(S[i, j]), 4)) for j in ordine[:quanti]]
