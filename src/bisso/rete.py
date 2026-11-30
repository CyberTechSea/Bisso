"""Median-joining network (Bandelt, Forster & Röhl 1999) e linkage disequilibrium fra caratteri binari.

Network: le sequenze osservate (righe 0/1 della matrice, pesate) sono unite dalla rete di minima estensione con
tolleranza ε (unione degli alberi di minima estensione); per ogni terna di nodi in cui almeno due coppie sono
collegate si calcola il vettore mediano (maggioranza per carattere) e lo si aggiunge se il suo costo di
collegamento non supera il minimo + ε. Si ripete finché non compaiono nuovi mediani, poi si tolgono i mediani
con meno di tre collegamenti. I mediani sono gli «antenati non osservati»: documenti intermedi che nessuno ha
pubblicato ma che spiegano con meno passi le somiglianze fra quelli osservati.

Linkage disequilibrium: per ogni coppia di caratteri binari, D = p11 − p1·q1, r² = D² / (p1 q1 (1−p1)(1−q1)),
D' = D / Dmax; test dei quattro gameti (Hudson & Kaplan 1985): le coppie in cui compaiono tutte e quattro le
combinazioni sono incompatibili con un solo albero senza omoplasia, cioè segnalano copia da più fonti
(l'equivalente della ricombinazione) o convergenza.
"""
from __future__ import annotations

import itertools

import numpy as np


# ---------------------------------------------------------------- median-joining
def _dist(A: np.ndarray, B: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Distanza di Hamming pesata fra le righe di A e di B (matrici 0/1)."""
    A = A.astype(np.float32)
    B = B.astype(np.float32)
    ww = w.astype(np.float32)
    # |a-b| = a + b - 2ab
    return (A * ww) @ np.ones((A.shape[1], B.shape[0]), np.float32) + (np.ones((A.shape[0], A.shape[1]), np.float32) @ (B * ww).T) - 2 * (A * ww) @ B.T


def _msn(D: np.ndarray, eps: float) -> set[tuple[int, int]]:
    """Unione degli alberi di minima estensione con tolleranza eps (Bandelt et al. 1999)."""
    n = D.shape[0]
    archi = sorted((D[i, j], i, j) for i in range(n) for j in range(i + 1, n))
    padre = list(range(n))

    def trova(x):
        while padre[x] != x:
            padre[x] = padre[padre[x]]
            x = padre[x]
        return x
    out: set[tuple[int, int]] = set()
    k = 0
    while k < len(archi):
        d = archi[k][0]
        gruppo = []
        while k < len(archi) and archi[k][0] <= d + eps:
            gruppo.append(archi[k])
            k += 1
        # un arco entra se i due estremi non sono già collegati da archi più corti
        nuovi = [(i, j) for _, i, j in gruppo if trova(i) != trova(j)]
        out.update(nuovi)
        for i, j in nuovi:
            padre[trova(i)] = trova(j)
        if len({trova(x) for x in range(n)}) == 1 and k < len(archi) and archi[k][0] > d + eps:
            break
    return out


def median_joining(X: np.ndarray, w: np.ndarray, eps: float = 0.0, max_mediani: int = 400, ascolta=None,
                   max_archi_per_nodo: float = 3.0) -> dict:
    """X: osservati × caratteri (0/1, senza mancanti). Restituisce nodi (osservati poi mediani) e archi pesati."""
    X = X.astype(np.int8)
    w = w.astype(float)
    # caratteri variabili soltanto
    var = (X.min(0) != X.max(0))
    X, w = X[:, var], w[var]
    oss, inv = np.unique(X, axis=0, return_inverse=True)
    inv = inv.ravel()
    nodi = [r for r in oss]
    n_oss = len(nodi)
    chiavi = {r.tobytes() for r in nodi}
    giro = 0
    troppi = False
    while True:
        giro += 1
        N = np.stack(nodi)
        D = _dist(N, N, w)
        rete = _msn(D, eps)
        if len(rete) > max_archi_per_nodo * len(nodi):
            troppi = True
            break
        adj = {i: set() for i in range(len(nodi))}
        for i, j in rete:
            adj[i].add(j)
            adj[j].add(i)
        cand = {}
        terne = set()
        for u in adj:
            for v, x in itertools.combinations(sorted(adj[u]), 2):
                terne.add(tuple(sorted((u, v, x))))
        for u, v, x in terne:
            m = ((N[u].astype(int) + N[v] + N[x]) >= 2).astype(np.int8)
            k = m.tobytes()
            if k in chiavi or k in cand:
                continue
            costo = float((w * (m != N[u])).sum() + (w * (m != N[v])).sum() + (w * (m != N[x])).sum())
            cand[k] = (costo, m)
        if not cand:
            break
        minimo = min(c for c, _ in cand.values())
        nuovi = [m for c, m in cand.values() if c <= minimo + eps]
        for m in nuovi:
            if len(nodi) - n_oss >= max_mediani:
                break
            nodi.append(m)
            chiavi.add(m.tobytes())
        if ascolta:
            ascolta({"giro": giro, "mediani": len(nodi) - n_oss, "nuovi": len(nuovi)})
        if len(nodi) - n_oss >= max_mediani:
            break
    # potatura dei mediani superflui (grado < 3)
    while True:
        N = np.stack(nodi)
        D = _dist(N, N, w)
        rete = _msn(D, eps)
        grado = np.zeros(len(nodi), int)
        for i, j in rete:
            grado[i] += 1
            grado[j] += 1
        via = [i for i in range(n_oss, len(nodi)) if grado[i] < 3]
        if not via:
            break
        nodi = [m for i, m in enumerate(nodi) if i not in set(via)]
    N = np.stack(nodi)
    D = _dist(N, N, w)
    rete = _msn(D, eps)
    gruppi_oss = [list(np.where(inv == i)[0]) for i in range(n_oss)]
    return {"nodi": len(nodi), "osservati": n_oss, "mediani": len(nodi) - n_oss, "membri": gruppi_oss,
            "archi": [[int(i), int(j), round(float(D[i, j]), 2)] for i, j in sorted(rete)],
            "lunghezza": round(float(sum(D[i, j] for i, j in rete)), 2), "giri": giro, "eps": eps,
            "interrotta": troppi}


# ---------------------------------------------------------------- linkage disequilibrium
def ld(X: np.ndarray, posizioni: list[tuple[int, int]] | None = None, massimo: int = 300) -> dict:
    """r², D' e test dei quattro gameti fra caratteri binari (colonne di X, senza mancanti).

    `posizioni`: per ogni carattere (documento di riferimento, posizione in parole) per il decadimento con la distanza.
    """
    X = X.astype(float)
    n, m = X.shape
    p = X.mean(0)
    sel = np.where((p > 0) & (p < 1))[0]
    if len(sel) > massimo:                               # i più frequenti e informativi
        ordine = np.argsort(-np.minimum(p[sel], 1 - p[sel]), kind="stable")[:massimo]
        sel = np.sort(sel[ordine])
    if posizioni:
        sel = np.array(sorted(sel, key=lambda j: posizioni[j]))
    Y = X[:, sel]
    q = Y.mean(0)
    p11 = (Y.T @ Y) / n
    D = p11 - np.outer(q, q)
    den = np.outer(q * (1 - q), q * (1 - q))
    r2 = np.where(den > 0, D ** 2 / np.maximum(den, 1e-12), 0.0)
    dmax = np.where(D >= 0, np.minimum(np.outer(q, 1 - q), np.outer(1 - q, q)), np.minimum(np.outer(q, q), np.outer(1 - q, 1 - q)))
    dprime = np.where(dmax > 0, np.abs(D) / np.maximum(dmax, 1e-12), 0.0)
    # quattro gameti
    n11 = Y.T @ Y
    n10 = Y.T @ (1 - Y)
    n01 = (1 - Y).T @ Y
    n00 = (1 - Y).T @ (1 - Y)
    quattro = (n11 > 0) & (n10 > 0) & (n01 > 0) & (n00 > 0)
    iu = np.triu_indices(len(sel), 1)
    out = {"caratteri": [int(j) for j in sel], "r2": np.round(r2, 3).tolist(), "incompatibili": float(quattro[iu].mean()) if len(iu[0]) else 0.0,
           "r2_medio": float(r2[iu].mean()) if len(iu[0]) else 0.0, "dprime_medio": float(dprime[iu].mean()) if len(iu[0]) else 0.0}
    if posizioni:
        dist, val, inc = [], [], []
        for a, b in zip(*iu):
            pa, pb = posizioni[sel[a]], posizioni[sel[b]]
            if pa[0] == pb[0]:
                dist.append(abs(pa[1] - pb[1]))
                val.append(r2[a, b])
                inc.append(quattro[a, b])
        if dist:
            dist, val, inc = np.array(dist), np.array(val), np.array(inc)
            limiti = np.unique(np.quantile(dist, np.linspace(0, 1, 11)))
            classi = []
            for lo, hi in zip(limiti, limiti[1:]):
                k = (dist >= lo) & (dist <= hi)
                if k.sum():
                    classi.append({"da": int(lo), "a": int(hi), "r2": round(float(val[k].mean()), 3),
                                   "incompatibili": round(float(inc[k].mean()), 3), "coppie": int(k.sum())})
            out["decadimento"] = classi
    return out
