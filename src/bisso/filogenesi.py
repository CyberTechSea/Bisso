"""Massima parsimonia e massima verosimiglianza su caratteri binari, con bootstrap.

Tutto in numpy, senza programmi esterni, perché le analisi devono poter mandare eventi in tempo reale alla
console; la matrice si esporta in NEXUS per rifare le stesse analisi con PAUP*, TNT o IQ-TREE.

- Caratteri binari 0/1 con dati mancanti «?» (insieme di stati {0,1}); i caratteri sono compressi in pattern
  con un peso (numero di caratteri con quel pattern).
- Parsimonia di Fitch (caratteri non ordinati, pesi uguali); ricerca: albero di partenza (neighbor joining sulle
  distanze di Hamming, o addizione per passi in ordine casuale) e poi scambi NNI fino a nessun miglioramento.
- Verosimiglianza: modello Mk a due stati (Lewis 2001) con correzione per l'acquisizione dei soli caratteri
  variabili (Mkv). P(stesso stato) = ½ + ½·e^(−2t), t in cambiamenti attesi per carattere. Lunghezze dei rami
  ottimizzate una per una (Brent sul logaritmo); ricerca NNI con ottimizzazione del ramo centrale, poi passate
  complete sulle lunghezze.
- Bootstrap non parametrico: ricampionamento dei caratteri; ogni replica rifà la ricerca MP e ML; le bipartizioni
  sono contate e riportate come supporto MP/ML sui nodi dell'albero ML migliore.
- Indici di consistenza (CI) e di ritenzione (RI) dell'albero MP.

Riferimenti: Fitch 1971; Felsenstein 1981, 1985; Lewis 2001; Saitou & Nei 1987; Farris 1989 (RI).
"""
from __future__ import annotations

import math
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import minimize_scalar


# ---------------------------------------------------------------- dati
@dataclass
class Matrice:
    taxa: list[str]
    dati: np.ndarray            # taxa × caratteri, valori 0, 1, -1 (= «?»)
    nomi: list[str] = field(default_factory=list)       # nome di ogni carattere
    tipi: list[str] = field(default_factory=list)       # famiglia: blocco, sezione, ordine, difetto
    pesi: np.ndarray | None = None                      # caratteri ripetuti (blocchi con lo stesso pattern)

    def __post_init__(self):
        if self.pesi is None:
            self.pesi = np.ones(self.dati.shape[1], dtype=float)

    def pattern(self, pesi: np.ndarray | None = None):
        """Pattern unici (colonne) e loro pesi; scarta i caratteri non variabili fra i taxa osservati."""
        w = self.pesi if pesi is None else pesi
        D = self.dati
        oss0 = (D == 0).sum(0)
        oss1 = (D == 1).sum(0)
        var = (oss0 > 0) & (oss1 > 0) & (w > 0)
        cols = D[:, var].T
        ww = w[var]
        if cols.size == 0:
            return np.zeros((self.dati.shape[0], 0), dtype=np.int8), np.zeros(0)
        uniq, inv = np.unique(cols, axis=0, return_inverse=True)
        pw = np.bincount(inv.ravel(), weights=ww)
        return uniq.T.astype(np.int8), pw

    def nexus(self) -> str:
        n, m = self.dati.shape
        sim = {0: "0", 1: "1", -1: "?"}
        lun = max(len(_nome_nexus(t)) for t in self.taxa) + 2
        righe = [f"  {_nome_nexus(t):<{lun}}" + "".join(sim[int(x)] for x in self.dati[i]) for i, t in enumerate(self.taxa)]
        # i pesi diventano ripetizioni del carattere solo se interi; altrimenti un blocco WTSET
        pes = " ".join(f"{int(p)}:{j + 1}" for j, p in enumerate(self.pesi) if p != 1)
        out = ["#NEXUS", "[Matrice prodotta da BISSO: caratteri binari, ? = mancante]", "BEGIN DATA;",
               f"  DIMENSIONS NTAX={n} NCHAR={m};", '  FORMAT DATATYPE=STANDARD SYMBOLS="01" MISSING=? GAP=-;',
               "  CHARLABELS", "    " + " ".join(f"'{c[:40]}'" for c in self.nomi) + ";" if self.nomi else "", "MATRIX",
               *righe, ";", "END;"]
        if pes:
            out += ["BEGIN ASSUMPTIONS;", f"  WTSET * pesi = {pes};", "END;"]
        return "\n".join(x for x in out if x != "") + "\n"


def _nome_nexus(t: str) -> str:
    return "'" + t.replace("'", "") + "'"


# ---------------------------------------------------------------- albero
class Albero:
    """Albero binario radicato (la radice è solo un punto di calcolo; i modelli sono reversibili).

    Foglie 0..n-1, nodi interni n..2n-2; figli[v] = (a, b); padre[v]; bl[v] = lunghezza del ramo verso il padre.
    """

    def __init__(self, n: int):
        self.n = n
        self.figli: dict[int, list[int]] = {}
        self.padre = np.full(2 * n - 1, -1, dtype=int)
        self.bl = np.full(2 * n - 1, 0.05)
        self.radice = -1

    def copia(self) -> "Albero":
        t = Albero(self.n)
        t.figli = {k: list(v) for k, v in self.figli.items()}
        t.padre = self.padre.copy()
        t.bl = self.bl.copy()
        t.radice = self.radice
        return t

    def postordine(self) -> list[int]:
        out, pila = [], [(self.radice, False)]
        while pila:
            v, visto = pila.pop()
            if v < self.n:
                out.append(v)
                continue
            if visto:
                out.append(v)
            else:
                pila.append((v, True))
                for c in self.figli[v]:
                    pila.append((c, False))
        return out

    def interni_postordine(self) -> list[int]:
        return [v for v in self.postordine() if v >= self.n]

    def foglie_sotto(self) -> dict[int, int]:
        """Bitmask (intero Python) delle foglie sotto ogni nodo."""
        m = {}
        for v in self.postordine():
            m[v] = (1 << v) if v < self.n else m[self.figli[v][0]] | m[self.figli[v][1]]
        return m

    def bipartizioni(self, esterno: int = 0) -> set[int]:
        """Bipartizioni non banali, ciascuna come insieme (bitmask) di foglie dal lato che non contiene `esterno`."""
        tutte = (1 << self.n) - 1
        m = self.foglie_sotto()
        out = set()
        for v, s in m.items():
            if v == self.radice:
                continue
            if s >> esterno & 1:
                s = tutte ^ s
            k = bin(s).count("1")
            if 2 <= k <= self.n - 2:
                out.add(s)
        return out

    def newick(self, nomi: list[str], esterno: int = 0, supporti: dict[int, str] | None = None, lunghezze: bool = True) -> str:
        r = self.radicato_su(esterno)
        m = r.foglie_sotto()
        tutte = (1 << r.n) - 1

        def nome(x):
            return "'" + nomi[x].replace("'", "") + "'"

        def rec(v):
            lu = f":{r.bl[v]:.6f}" if lunghezze and v != r.radice else ""
            if v < r.n:
                return nome(v) + lu
            s = m[v]
            if s & 1:                       # chiave canonica: il lato senza la foglia 0
                s = tutte ^ s
            et = (supporti or {}).get(s, "")
            return "(" + ",".join(rec(c) for c in r.figli[v]) + ")" + et + lu
        return rec(r.radice) + ";"

    def radicato_su(self, foglia: int) -> "Albero":
        """Copia con la radice sul ramo della foglia indicata (la foglia è il primo figlio della radice)."""
        t = self.copia()
        if t.padre[foglia] == t.radice:
            fr = t.figli[t.radice]
            if fr[0] != foglia:
                fr.reverse()
            return t
        # vicini non orientati
        adj: dict[int, dict[int, float]] = {}
        for v in range(2 * t.n - 1):
            p = t.padre[v]
            if p >= 0:
                adj.setdefault(v, {})[p] = t.bl[v]
                adj.setdefault(p, {})[v] = t.bl[v]
        # la vecchia radice ha grado 2: la si toglie unendo i suoi due rami
        r = t.radice
        a, b = list(adj[r])
        la, lb = adj[r][a], adj[r][b]
        del adj[a][r], adj[b][r]
        adj[a][b] = adj[b][a] = la + lb
        del adj[r]
        # nuova radice sul ramo foglia–vicino
        q = next(iter(adj[foglia]))
        lq = adj[foglia][q]
        del adj[foglia][q], adj[q][foglia]
        adj[r] = {foglia: 0.0, q: lq}
        adj[foglia][r] = 0.0
        adj[q][r] = lq
        out = Albero(t.n)
        out.radice = r
        pila, visti = [(r, -1)], {r}
        while pila:
            v, p = pila.pop()
            if p >= 0:
                out.padre[v] = p
                out.bl[v] = adj[v][p]
            figli = [c for c in adj[v] if c != p]
            if v >= t.n or v == r:
                out.figli[v] = figli
            for c in figli:
                if c not in visti:
                    visti.add(c)
                    pila.append((c, v))
        fr = out.figli[r]
        if fr[0] != foglia:
            fr.reverse()
        # la lunghezza totale del ramo della foglia va tutta sulla foglia
        out.bl[foglia] = lq
        out.bl[q] = 0.0
        return out

    def rami_interni(self) -> list[int]:
        """Nodi interni v (non radice) il cui ramo verso il padre è interno."""
        return [v for v in self.figli if v != self.radice]


def da_figli(n: int, figli: dict[int, list[int]], radice: int, bl: dict[int, float] | None = None) -> Albero:
    t = Albero(n)
    t.figli = {k: list(v) for k, v in figli.items()}
    t.radice = radice
    for p, cc in figli.items():
        for c in cc:
            t.padre[c] = p
    if bl:
        for k, v in bl.items():
            t.bl[k] = v
    return t


# ---------------------------------------------------------------- partenze
def hamming(dati: np.ndarray, pesi: np.ndarray) -> np.ndarray:
    n = dati.shape[0]
    D = np.zeros((n, n))
    for i in range(n):
        ok = (dati[i] >= 0) & (dati >= 0)
        diff = (dati[i] != dati) & ok
        D[i] = (diff * pesi).sum(1) / np.maximum((ok * pesi).sum(1), 1e-9)
    return D


def neighbor_joining(D: np.ndarray) -> Albero:
    n = D.shape[0]
    t = Albero(n)
    nodi = list(range(n))
    M = D.astype(float).copy()
    prossimo = n
    bl = {}
    while len(nodi) > 3:
        k = len(nodi)
        r = M.sum(1)
        Q = (k - 2) * M - r[:, None] - r[None, :]
        np.fill_diagonal(Q, np.inf)
        i, j = np.unravel_index(np.argmin(Q), Q.shape)
        if i > j:
            i, j = j, i
        li = 0.5 * M[i, j] + (r[i] - r[j]) / (2 * (k - 2))
        lj = M[i, j] - li
        u = prossimo
        prossimo += 1
        t.figli[u] = [nodi[i], nodi[j]]
        bl[nodi[i]], bl[nodi[j]] = max(li, 1e-4), max(lj, 1e-4)
        du = 0.5 * (M[i] + M[j] - M[i, j])
        M = np.delete(np.delete(M, [i, j], 0), [i, j], 1)
        du = np.delete(du, [i, j])
        M = np.vstack([np.hstack([M, du[:, None]]), np.append(du, 0)[None, :]])
        nodi = [x for h, x in enumerate(nodi) if h not in (i, j)] + [u]
    a, b, c = nodi
    # radice binaria: (a, (b, c))
    u = prossimo
    t.figli[u] = [b, c]
    r = prossimo + 1
    t.figli[r] = [a, u]
    t.radice = r
    for p, cc in t.figli.items():
        for x in cc:
            t.padre[x] = p
    d_ab, d_ac, d_bc = M[0, 1], M[0, 2], M[1, 2]
    bl[a] = max(0.5 * (d_ab + d_ac - d_bc), 1e-4)
    bl[b] = max(0.5 * (d_ab + d_bc - d_ac), 1e-4)
    bl[c] = max(0.5 * (d_ac + d_bc - d_ab), 1e-4)
    bl[u] = 1e-4
    for k, v in bl.items():
        t.bl[k] = min(v, 5.0)
    return t


# ---------------------------------------------------------------- parsimonia di Fitch
def _insiemi_foglie(pat: np.ndarray) -> np.ndarray:
    """Insiemi di stati come bit: 1 = {0}, 2 = {1}, 3 = {0,1} (mancante)."""
    S = np.where(pat == 0, 1, np.where(pat == 1, 2, 3)).astype(np.uint8)
    return S


def fitch(t: Albero, S: np.ndarray, w: np.ndarray) -> float:
    ins = {}
    costo = 0.0
    for v in t.postordine():
        if v < t.n:
            ins[v] = S[v]
            continue
        a, b = (ins[c] for c in t.figli[v])
        x = a & b
        vuoto = x == 0
        costo += float(w[vuoto].sum())
        ins[v] = np.where(vuoto, a | b, x)
    return costo


def _nni_mosse(t: Albero):
    """Per ogni ramo interno (v, padre u): scambio del fratello di v con ciascuno dei due figli di v."""
    for v in t.rami_interni():
        u = t.padre[v]
        s = t.figli[u][0] if t.figli[u][1] == v else t.figli[u][1]
        for c in t.figli[v]:
            yield v, u, s, c


def _scambia(t: Albero, v, u, s, c) -> Albero:
    x = t.copia()
    fu, fv = x.figli[u], x.figli[v]
    fu[fu.index(s)] = c
    fv[fv.index(c)] = s
    x.padre[c], x.padre[s] = u, v
    return x


def ricerca_mp(S: np.ndarray, w: np.ndarray, partenza: Albero, max_giri: int = 50, ascolta=None) -> tuple[Albero, float]:
    t, best = partenza, fitch(partenza, S, w)
    for giro in range(max_giri):
        migliorato = False
        for mossa in list(_nni_mosse(t)):
            x = _scambia(t, *mossa)
            c = fitch(x, S, w)
            if c < best - 1e-9:
                t, best, migliorato = x, c, True
                break
        if ascolta:
            ascolta({"fase": "mp", "giro": giro, "lunghezza": best})
        if not migliorato:
            break
    return t, best


def addizione_per_passi(S: np.ndarray, w: np.ndarray, rng: np.random.Generator) -> Albero:
    n = S.shape[0]
    ordine = list(rng.permutation(n))
    a, b, c = ordine[:3]
    t = Albero(n)
    u, r = n, n + 1
    t.figli = {u: [b, c], r: [a, u]}
    t.radice = r
    for p, cc in t.figli.items():
        for x in cc:
            t.padre[x] = p
    prossimo = n + 2
    for x in ordine[3:]:
        migliore, mc = None, float("inf")
        presenti = _presenti(t)
        for e in [v for v in presenti if v != t.radice]:
            y = _inserisci(t, x, e, prossimo)
            c = fitch(y, S, w)
            if c < mc:
                migliore, mc = y, c
        t = migliore
        prossimo += 1
    return t


def _presenti(t: Albero) -> set[int]:
    return set(t.postordine())


def _inserisci(t: Albero, x: int, e: int, nuovo: int) -> Albero:
    y = t.copia()
    p = y.padre[e]
    fp = y.figli[p]
    fp[fp.index(e)] = nuovo
    y.figli[nuovo] = [e, x]
    y.padre[nuovo] = p
    y.padre[e] = nuovo
    y.padre[x] = nuovo
    y.bl[nuovo] = y.bl[e] / 2
    y.bl[e] = y.bl[e] / 2
    y.bl[x] = 0.05
    return y


def ci_ri(t: Albero, pat: np.ndarray, w: np.ndarray) -> tuple[float, float]:
    """Indice di consistenza e di ritenzione (Farris 1989) per caratteri binari."""
    S = _insiemi_foglie(pat)
    L = fitch(t, S, w)
    oss0 = (pat == 0).sum(0)
    oss1 = (pat == 1).sum(0)
    m = float((w * ((oss0 > 0) & (oss1 > 0))).sum())          # minimo: un passo per carattere variabile
    g = float((w * np.minimum(oss0, oss1)).sum())              # massimo su una stella
    ci = m / L if L else 1.0
    ri = (g - L) / (g - m) if g > m else 1.0
    return ci, ri


# ---------------------------------------------------------------- verosimiglianza Mkv
PI = np.array([0.5, 0.5])


def _P(t: float) -> np.ndarray:
    e = math.exp(-2.0 * t)
    s, d = 0.5 + 0.5 * e, 0.5 - 0.5 * e
    return np.array([[s, d], [d, s]])


class Verosimiglianza:
    """Pattern più i due pattern costanti fittizi (peso 0) per la correzione Mkv."""

    def __init__(self, pat: np.ndarray, w: np.ndarray):
        n = pat.shape[0]
        costanti = np.stack([np.zeros(n, np.int8), np.ones(n, np.int8)], 1)
        tutto = np.hstack([pat, costanti])
        self.w = np.append(w, [0.0, 0.0])
        self.W = float(w.sum())
        self.foglie = np.zeros((n, tutto.shape[1], 2))
        self.foglie[:, :, 0] = (tutto == 0) | (tutto < 0)
        self.foglie[:, :, 1] = (tutto == 1) | (tutto < 0)

    def giu(self, t: Albero) -> dict[int, np.ndarray]:
        D = {}
        for v in t.postordine():
            if v < t.n:
                D[v] = self.foglie[v]
            else:
                a, b = t.figli[v]
                D[v] = (D[a] @ _P(t.bl[a]).T) * (D[b] @ _P(t.bl[b]).T)
        return D

    def _da_siti(self, L: np.ndarray) -> float:
        L = np.maximum(L, 1e-300)
        lv = max(1.0 - L[-2] - L[-1], 1e-300)
        return float((self.w[:-2] * np.log(L[:-2])).sum() - self.W * math.log(lv))

    def lnL(self, t: Albero, D=None) -> float:
        D = D or self.giu(t)
        return self._da_siti(D[t.radice] @ PI)

    def su(self, t: Albero, D) -> dict[int, np.ndarray]:
        """Messaggio dal resto dell'albero al padre di v, escluso il sottoalbero di v (vettore sugli stati del padre)."""
        U = {}
        pila = [t.radice]
        sopra = {t.radice: np.broadcast_to(PI, D[t.radice].shape)}
        while pila:
            u = pila.pop()
            if u < t.n:
                continue
            a, b = t.figli[u]
            for v, s in ((a, b), (b, a)):
                msg = sopra[u] * (D[s] @ _P(t.bl[s]).T)
                U[v] = msg
                sopra[v] = msg @ _P(t.bl[v])
                pila.append(v)
        return U

    def ottimizza_ramo(self, t: Albero, v: int, U, D) -> float:
        A, B = U[v], D[v]

        def f(lt):
            P = _P(math.exp(lt))
            return -self._da_siti(((A @ P) * B).sum(1))
        r = minimize_scalar(f, bounds=(math.log(1e-6), math.log(10.0)), method="bounded", options={"xatol": 1e-3})
        t.bl[v] = math.exp(r.x)
        return -r.fun

    def ottimizza_rami(self, t: Albero, passate: int = 3, tolleranza: float = 1e-3) -> float:
        prec = -float("inf")
        val = prec
        for _ in range(passate):
            for v in [x for x in t.postordine() if x != t.radice]:
                D = self.giu(t)
                U = self.su(t, D)
                val = self.ottimizza_ramo(t, v, U, D)
            if val - prec < tolleranza:
                break
            prec = val
        return self.lnL(t)


def ricerca_ml(V: Verosimiglianza, partenza: Albero, max_giri: int = 30, ascolta=None) -> tuple[Albero, float]:
    t = partenza.copia()
    best = V.ottimizza_rami(t, passate=2)
    for giro in range(max_giri):
        migliorato = False
        for mossa in list(_nni_mosse(t)):
            x = _scambia(t, *mossa)
            D = V.giu(x)
            U = V.su(x, D)
            lv = V.ottimizza_ramo(x, mossa[0], U, D)
            if lv > best + 1e-4:
                best = V.ottimizza_rami(x, passate=1)
                t, migliorato = x, True
                break
        if ascolta:
            ascolta({"fase": "ml", "giro": giro, "lnL": best})
        if not migliorato:
            break
    best = V.ottimizza_rami(t, passate=3)
    return t, best


# ---------------------------------------------------------------- analisi completa
def analisi_mp(pat, w, rng, partenze: int = 5, ascolta=None):
    S = _insiemi_foglie(pat)
    cand = [neighbor_joining(hamming(pat, w))] + [addizione_per_passi(S, w, rng) for _ in range(max(partenze - 1, 0))]
    best_t, best = None, float("inf")
    for i, p in enumerate(cand):
        t, c = ricerca_mp(S, w, p, ascolta=ascolta)
        if c < best:
            best_t, best = t, c
    return best_t, best


def _replica(args):
    pat, w_orig, seme, fa_ml = args
    rng = np.random.default_rng(seme)
    # ricampionamento dei caratteri: i pesi dei pattern sono conteggi di caratteri
    tot = int(round(w_orig.sum()))
    idx = rng.choice(len(w_orig), size=tot, p=w_orig / w_orig.sum())
    w = np.bincount(idx, minlength=len(w_orig)).astype(float)
    S = _insiemi_foglie(pat)
    t0 = neighbor_joining(hamming(pat, np.maximum(w, 1e-9)))
    tmp, _ = ricerca_mp(S, w, t0)
    out = {"seme": int(seme), "mp": sorted(tmp.bipartizioni())}
    if fa_ml:
        keep = w > 0
        V = Verosimiglianza(pat[:, keep], w[keep])
        tml, _ = ricerca_ml(V, tmp)
        out["ml"] = sorted(tml.bipartizioni())
    return out


def bootstrap(pat, w, repliche: int = 200, seme: int = 1, ml: bool = True, processi: int | None = None, ascolta=None):
    """Repliche in parallelo; `ascolta` riceve ogni replica appena finisce (per aggiornare i supporti dal vivo)."""
    processi = processi or max(1, (os.cpu_count() or 2) - 0)
    semi = np.random.SeedSequence(seme).generate_state(repliche)
    conta_mp: dict[int, int] = {}
    conta_ml: dict[int, int] = {}
    fatte = 0
    lavori = [(pat, w, int(s), ml) for s in semi]
    if processi == 1:
        it = (_replica(a) for a in lavori)
    else:
        ex = ProcessPoolExecutor(max_workers=processi)
        it = (f.result() for f in as_completed([ex.submit(_replica, a) for a in lavori]))
    try:
        for r in it:
            fatte += 1
            for s in r["mp"]:
                conta_mp[s] = conta_mp.get(s, 0) + 1
            for s in r.get("ml", []):
                conta_ml[s] = conta_ml.get(s, 0) + 1
            if ascolta:
                ascolta({"fase": "bootstrap", "fatte": fatte, "totale": repliche, "mp": conta_mp, "ml": conta_ml})
    finally:
        if processi != 1:
            ex.shutdown(wait=False, cancel_futures=True)
    return conta_mp, conta_ml, fatte


def maggioranza(conte: dict[int, int], n_rep: int, soglia: float = 0.5) -> list[int]:
    """Bipartizioni compatibili presenti in più della soglia delle repliche (consenso a maggioranza)."""
    return [s for s, c in sorted(conte.items(), key=lambda x: -x[1]) if c / n_rep > soglia]


def rf(a: set[int], b: set[int]) -> int:
    """Distanza di Robinson–Foulds fra due insiemi di bipartizioni."""
    return len(a ^ b)


# ---------------------------------------------------------------- simulazione (per i test)
def simula(t: Albero, caratteri: int, rng: np.random.Generator, solo_variabili: bool = True) -> np.ndarray:
    out = []
    while len(out) < caratteri:
        stati = {t.radice: int(rng.random() < 0.5)}
        for v in reversed(t.postordine()):
            if v == t.radice:
                continue
            p = t.padre[v]
            cambia = rng.random() < (0.5 - 0.5 * math.exp(-2 * t.bl[v]))
            stati[v] = stati[p] ^ int(cambia)
        col = np.array([stati[i] for i in range(t.n)], dtype=np.int8)
        if solo_variabili and (col.min() == col.max()):
            continue
        out.append(col)
    return np.stack(out, 1)


def albero_casuale(n: int, rng: np.random.Generator, lunghezza=(0.05, 0.3)) -> Albero:
    t = Albero(n)
    nodi = list(range(n))
    prossimo = n
    while len(nodi) > 1:
        i, j = rng.choice(len(nodi), 2, replace=False)
        a, b = nodi[i], nodi[j]
        t.figli[prossimo] = [a, b]
        t.padre[a] = t.padre[b] = prossimo
        nodi = [x for h, x in enumerate(nodi) if h not in (i, j)] + [prossimo]
        prossimo += 1
    t.radice = nodi[0]
    t.bl = rng.uniform(*lunghezza, size=2 * n - 1)
    return t
