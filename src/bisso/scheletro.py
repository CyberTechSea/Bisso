"""Morfometria dello scheletro dei documenti: `bisso scheletro`.

I disciplinari di gara derivano da un modello comune (il bando tipo ANAC). Le sezioni del modello sono
trattate come punti omologhi, nel senso della morfometria geometrica: ogni disciplinare ne «porta» un
sottoinsieme, in un ordine e con estensioni proprie. Il modulo:

1. estrae i titoli di sezione del corpo (non l'indice) e li riconduce per omologia alle sezioni del modello;
2. rappresenta ogni sezione presente come un punto (centro nel testo, log-estensione pesata rispetto a una quota uguale);
3. allinea le configurazioni con l'analisi di Procrustes generalizzata (GPA). Per impostazione la GPA
   elimina traslazione e scala ma NON la rotazione, perché gli assi hanno significato (una rotazione
   mescolerebbe posizione ed estensione): è una scelta dichiarata, modificabile con `rotazione=True`;
4. stima i punti mancanti dal consenso (sezioni omesse) e li elenca a parte come omissioni;
5. calcola la distanza di Procrustes dal consenso, le componenti principali (morfospazio), l'allometria
   (forma contro la lunghezza del documento), la griglia thin-plate spline (TPS) e l'energia di flessione;
6. segnala le anomalie di struttura: salti e doppioni nella numerazione delle sezioni, inversioni d'ordine
   rispetto al modello, sezioni senza omologo;
7. ricostruisce una filogenesi delle copie: i documenti che condividono frasi rare (e quindi derivano da
   un antenato comune diverso dal modello) si raggruppano. La distanza è 1 − Jaccard sulle frasi rare;
   l'albero è UPGMA (media dei legami) ed è restituito anche in formato Newick.

Riferimenti: Bookstein 1989 (TPS); Gower 1975 e Rohlf & Slice 1990 (GPA); Mitteroecker & Schaefer 2022
(«Thirty years of geometric morphometrics»); ANAC, Bando tipo n. 1/2017 (servizi e forniture).
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from . import trace

# ---------------------------------------------------------------- modelli: bandi tipo ANAC 1/2017 e 1/2021
# Le sezioni stanno nei file JSON della libreria (bisso/modelli/): (chiave, titolo, espressione che riconosce
# l'omologo nei titoli). Vedi `libreria.py` per il formato e per aggiungere modelli propri.
from . import libreria as _lib

MODELLO_ANAC_2017 = _lib.carica("anac-2017")
MODELLO_ANAC_2021 = _lib.carica("anac-2021")
MODELLI = {"ANAC 1/2017": MODELLO_ANAC_2017, "ANAC 1/2021": MODELLO_ANAC_2021}

_TITOLO = re.compile(
    r"^[ \t]{0,60}(\d{1,2})(?:\.(\d{1,2}))?(?:\.[ \t]{0,12}|[ \t]{1,12})([A-ZÀÈÉÌÒÙ“\"«][A-Za-zÀ-ÿ’'`´ ,.;:\-–—/()0-9“”\"«»„]{3,})[ \t]*$", re.M)
_INDICE = re.compile(r"\.{4,}|…{2,}|\s{3,}\d{1,3}\s*$|\t\d{1,3}\s*$")


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return "".join(c for c in s if not unicodedata.combining(c)).upper().replace("’", "'")


@dataclass
class Sezione:
    numero: int
    titolo: str
    inizio: int            # offset nel testo
    fine: int = 0
    omologo: str | None = None


@dataclass
class Scheletro:
    id: str
    caratteri: int
    sezioni: list[Sezione]
    anomalie: list[dict] = field(default_factory=list)
    implicita: bool = False
    modello: str = ""

    @property
    def presenti(self) -> dict[str, Sezione]:
        out = {}
        for s in self.sezioni:
            if s.omologo and s.omologo not in out:
                out[s.omologo] = s
        return out


def estrai(id: str, testo: str, modelli: dict | list | None = None) -> Scheletro:
    """Scheletro del documento rispetto al modello che gli si adatta meglio.

    Il punteggio premia le sezioni riconosciute e penalizza inversioni d'ordine e sezioni senza omologo:
    un disciplinare telematico del 2022 letto con il modello del 2017 mostrerebbe finte inversioni
    (commissione prima dello svolgimento) e finte novità (piattaforma, tracciabilità).
    """
    if modelli is None:
        modelli = MODELLI
    if isinstance(modelli, list):
        modelli = {"modello": modelli}
    migliore, punti = None, -1e9
    for nome, m in modelli.items():
        sk = _estrai_con(id, testo, m)
        sk.modello = nome
        tipi = Counter(a["tipo"] for a in sk.anomalie)
        p = len(sk.presenti) - 2 * tipi["inversione d'ordine"] - tipi["sezione senza omologo"]
        if p > punti:
            migliore, punti = sk, p
    return migliore


def _estrai_con(id: str, testo: str, modello) -> Scheletro:
    """Titoli di primo livello del corpo, con omologia al modello e anomalie di numerazione."""
    testo = unicodedata.normalize("NFC", testo)     # «MODALITÀ» scritto con l'accento combinante
    righe = testo.splitlines(keepends=True)
    offs, o = [], 0
    for r in righe:
        offs.append(o)
        o += len(r)
    if getattr(modello, "estrazione", None) == "forma" or any(k == "anagrafica" for k, _, _ in modello):
        return _estrai_piao(id, testo, righe, offs, modello)
    grezze: list[Sezione] = []
    for i, r in enumerate(righe):
        m = _TITOLO.match(r.rstrip("\n"))
        if not m or m.group(2) or _INDICE.search(r.rstrip()):
            continue
        tit = m.group(3).strip()
        if re.search(r"\S {4,}\S", tit) and re.search(r"\d", tit):
            continue           # colonne con numeri o codici: una riga di tabella, non un titolo giustificato
        tit = re.sub(r" {2,}", " ", tit)
        testa = tit.split("(")[0]
        lettere = [c for c in testa if c.isalpha()]
        if len(lettere) < 6 or sum(c.isupper() for c in lettere) < 0.75 * len(lettere):
            continue           # i titoli sono in maiuscolo; «1. Documenti di gara» è una voce di elenco
        prec = righe[i - 1].strip() if i else ""
        if prec and prec.upper() == prec and sum(c.isalpha() for c in prec) >= 3 and not _TITOLO.match(righe[i - 1].rstrip("\n")):
            continue           # cella di tabella che va a capo, non un titolo
        # titolo spezzato su due righe: la riga dopo è tutta maiuscola e non numerata
        if i + 1 < len(righe):
            nxt = righe[i + 1].strip()
            if nxt and nxt.upper() == nxt and not _TITOLO.match(righe[i + 1].rstrip("\n")) and len(nxt) < 80 \
                    and sum(c.isalpha() for c in nxt) >= 3 and not re.search(r"\d{3,}", nxt):
                tit = f"{tit} {nxt}"
        grezze.append(Sezione(int(m.group(1)), re.sub(r"\s+", " ", tit), offs[i]))
    # la sequenza del corpo: si tiene la catena più lunga che parte da 1 (scarta i titoli di tabelle e allegati)
    corpo = _catena(grezze)
    implicita = False
    if len(corpo) < 6:
        alt = _senza_numeri(righe, offs, modello)
        if len(alt) > len(corpo):
            corpo, implicita = alt, True
    for a, b in zip(corpo, corpo[1:] + [None]):
        a.fine = b.inizio if b else len(testo)
    usati: set[str] = set()
    for s in corpo:
        k = _omologo(s.titolo, modello, usati)
        if k:
            s.omologo = k
            usati.add(k)
    sk = Scheletro(id, len(testo), corpo, implicita=implicita)
    sk.anomalie = [] if implicita else _anomalie(sk, modello)
    if implicita:
        sk.anomalie = [a for a in _anomalie(sk, modello) if a["tipo"] != "salto di numerazione"]
        sk.anomalie.insert(0, {"tipo": "numerazione implicita", "spiegazione":
                               "I titoli di sezione non hanno numero nel testo (numerazione automatica dell'editor, persa "
                               "nel PDF): i rinvii del tipo «art. N» non si possono controllare contro il testo, solo contro "
                               "la posizione. Le sezioni sono state riconosciute dal titolo."})
    return sk


def _estrai_piao(id, testo, righe, offs, modello) -> Scheletro:
    """PIAO: sezioni riconosciute dalla forma del titolo, dal primo titolo anagrafico (prima ci sono copertina,
    premessa e sommario, che nominano le sezioni senza esserle)."""
    from .modelli_piao import titoli_piao
    tit = titoli_piao(righe)
    usati: set[str] = set()
    cand = [(i, t, _omologo(t, modello, set())) for i, t in tit]
    inizio = next((i for i, t, k in cand if k == "anagrafica"), None)
    if inizio is None:
        inizio = next((i for i, t, k in cand if k == "valore_pubblico"), 0)
    corpo = []
    for i, t in tit:
        if i < inizio:
            continue
        k = _omologo(t, modello, usati)
        if k:
            usati.add(k)
            corpo.append(Sezione(len(corpo) + 1, t, offs[i], omologo=k))
    if len(corpo) < 3:
        alt = _titoli_brevi(righe, offs, modello)
        if len(alt) > len(corpo):
            corpo = alt
    for a, b in zip(corpo, corpo[1:] + [None]):
        a.fine = b.inizio if b else len(testo)
    sk = Scheletro(id, len(testo), corpo, implicita=True)
    sk.anomalie = [a for a in _anomalie(sk, modello) if a["tipo"] not in ("salto di numerazione",)]
    return sk


def _titoli_brevi(righe, offs, modello) -> list[Sezione]:
    """Titoli in maiuscolo/minuscolo (moduli compilati online, come la dichiarazione di accessibilità): riga breve
    isolata da una riga vuota, senza punto finale, che riconosce una sezione del modello."""
    out: list[Sezione] = []
    usati: set[str] = set()
    for i, r in enumerate(righe):
        t = r.strip()
        if not (4 <= len(t) <= 70) or t[-1] in ".,;:" or not t[:1].isupper() or (i and righe[i - 1].strip()):
            continue
        k = _omologo(t, modello, usati)
        if k:
            usati.add(k)
            out.append(Sezione(len(out) + 1, t, offs[i], omologo=k))
    return out


def _senza_numeri(righe, offs, modello) -> list[Sezione]:
    """Titoli non numerati: righe tutte maiuscole che riconoscono una sezione del modello, nell'ordine del testo."""
    out: list[Sezione] = []
    visti: set[str] = set()
    # il corpo comincia dalle premesse: i titoli prima (oggetto della procedura in copertina) non contano
    i = next((j for j, r in enumerate(righe) if re.fullmatch(r"\s*\d{0,2}\.?\s*PREMESS[AE]\s*", r.strip("\n"))), 0)
    while i < len(righe):
        r = righe[i].strip()
        if (len(r) >= 6 and r.upper() == r and sum(c.isalpha() for c in r) >= 6 and not re.search(r"\d", r)
                and not _INDICE.search(r) and len(r) < 110):
            tit = r
            if i + 1 < len(righe):
                nxt = righe[i + 1].strip()
                if nxt and nxt.upper() == nxt and len(nxt) < 60 and not re.search(r"\d", nxt) and sum(c.isalpha() for c in nxt) >= 3:
                    tit = f"{tit} {nxt}"
            k = _omologo(tit, modello, visti)
            if k:
                visti.add(k)
                out.append(Sezione(len(out) + 1, re.sub(r"\s+", " ", tit), offs[i]))
        i += 1
    for a, b in zip(out, out[1:]):
        a.fine = b.inizio
    return out


def _omologo(titolo: str, modello, usati: set[str]) -> str | None:
    """La sezione del modello riconosciuta più vicino all'inizio del titolo (la testa del titolo decide)."""
    t = _norm(titolo)
    migliore = None
    for ordine, (k, _, rx) in enumerate(modello):
        if k in usati:
            continue
        m = re.search(rx, t)
        if m and (migliore is None or m.start() < migliore[0]):
            migliore = (m.start(), ordine, k)
    return migliore[2] if migliore else None


def _catena(sez: list[Sezione]) -> list[Sezione]:
    """La sequenza di sezioni numerate del corpo: crescente, a passi piccoli, la più lunga possibile."""
    migliore: list[Sezione] = []
    for i, s in enumerate(sez):
        if s.numero != 1:
            continue
        cat = [s]
        for t in sez[i + 1:]:
            if cat[-1].numero <= t.numero <= cat[-1].numero + 3:
                if t.numero == cat[-1].numero and _norm(t.titolo) == _norm(cat[-1].titolo):
                    continue           # intestazione ripetuta a pagina nuova
                cat.append(t)
        if len(cat) > len(migliore):
            migliore = cat
    return migliore


def _anomalie(sk: Scheletro, modello) -> list[dict]:
    out = []
    nums = [s.numero for s in sk.sezioni]
    for a, b in zip(sk.sezioni, sk.sezioni[1:]):
        if b.numero > a.numero + 1:
            mancano = list(range(a.numero + 1, b.numero))
            out.append({"tipo": "salto di numerazione", "dopo": f"{a.numero}. {a.titolo}", "prima": f"{b.numero}. {b.titolo}",
                        "mancano": mancano, "offset": b.inizio,
                        "spiegazione": f"Dopo la sezione {a.numero} viene la {b.numero}: "
                                       f"{'manca la sezione' if len(mancano) == 1 else 'mancano le sezioni'} "
                                       f"{', '.join(map(str, mancano))}. Tipico di una sezione del modello tolta senza rinumerare."})
    for n, c in Counter(nums).items():
        if c > 1:
            tt = [s.titolo for s in sk.sezioni if s.numero == n]
            out.append({"tipo": "numero ripetuto", "numero": n, "titoli": tt,
                        "spiegazione": f"Il numero {n} è usato per {c} sezioni diverse."})
    ordine = {k: i for i, (k, _, _) in enumerate(modello)}
    pres = [(s, ordine[s.omologo]) for s in sk.sezioni if s.omologo]
    for (s1, o1), (s2, o2) in zip(pres, pres[1:]):
        if o2 < o1:
            out.append({"tipo": "inversione d'ordine", "sezioni": [s1.titolo, s2.titolo], "offset": s2.inizio,
                        "spiegazione": f"«{s2.titolo}» viene dopo «{s1.titolo}», mentre nel modello la precede."})
    for s in sk.sezioni:
        if not s.omologo:
            out.append({"tipo": "sezione senza omologo", "numero": s.numero, "titolo": s.titolo, "offset": s.inizio,
                        "spiegazione": "Sezione assente dal modello: un'aggiunta propria della stazione appaltante."})
    return out


# ---------------------------------------------------------------- geometria
PESO_ESTENSIONE = 0.25


def configurazione(sk: Scheletro, chiavi: list[str], peso: float = PESO_ESTENSIONE) -> np.ndarray:
    """Matrice k×2: x = centro della sezione nel testo (0–1), y = peso · log2(estensione / quota uguale)
    (0 = la sezione occupa 1/k del testo; +peso = il doppio). NaN per le sezioni assenti.

    Il peso dichiara quanto conta il «volume» di una sezione rispetto alla sua posizione: con 0,25 un
    raddoppio vale come uno spostamento di un quarto del testo. Il logaritmo rende simmetrici
    raddoppio e dimezzamento e impedisce che le sezioni lunghe (buste, requisiti) dominino la forma.

    La coppia (inizio, fine) sarebbe più immediata ma i punti cadono quasi su una retta e la TPS diventa
    mal condizionata; (centro, estensione relativa) separa la posizione dal peso della sezione.
    """
    pres = sk.presenti
    n = max(sk.caratteri, 1)
    X = np.full((len(chiavi), 2), np.nan)
    for i, k in enumerate(chiavi):
        if k in pres:
            a, b = pres[k].inizio / n, pres[k].fine / n
            X[i] = ((a + b) / 2, peso * math.log2(max(b - a, 1e-4) * len(chiavi)))
    return X


def _centra(X: np.ndarray) -> tuple[np.ndarray, float]:
    Y = X - X.mean(0)
    cs = float(np.sqrt((Y ** 2).sum()))
    return (Y / cs if cs > 0 else Y), cs


def _ruota(Y: np.ndarray, M: np.ndarray) -> np.ndarray:
    U, _, Vt = np.linalg.svd(Y.T @ M)
    R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1
        R = U @ Vt
    return Y @ R


def gpa(configs: list[np.ndarray], rotazione: bool = False, iter_max: int = 50, ascolta=None) -> tuple[list[np.ndarray], np.ndarray, list[float]]:
    """Procrustes generalizzata con punti mancanti stimati dal consenso (sostituzione iterativa).

    Restituisce le configurazioni allineate, il consenso e la dimensione di centroide originale.
    """
    k = configs[0].shape[0]
    mancanti = [np.isnan(X).any(1) for X in configs]
    # partenza: i mancanti presi dalla media grezza dei presenti
    media0 = np.nanmean(np.stack(configs), 0)
    media0 = np.where(np.isnan(media0), 0.5, media0)
    lav = [np.where(np.isnan(X), media0, X) for X in configs]
    for giro in range(iter_max):
        al, cs = [], []
        for X in lav:
            Y, c = _centra(X)
            al.append(Y)
            cs.append(c)
        M = al[0]
        for _ in range(20):
            if rotazione:
                al = [_ruota(Y, M) for Y in al]
            M2, _ = _centra(np.mean(al, 0))
            if np.abs(M2 - M).max() < 1e-10:
                break
            M = M2
        # rimette i mancanti al posto del consenso, riportato nel sistema del singolo documento
        nuovo = []
        for X, Y, c, miss in zip(lav, al, cs, mancanti):
            if not miss.any():
                nuovo.append(X)
                continue
            Z = X.copy()
            pres = ~miss
            # trasformazione consenso → documento stimata sui soli presenti (scala e traslazione)
            A, B = M[pres], X[pres]
            a0, b0 = A.mean(0), B.mean(0)
            s = np.sqrt(((B - b0) ** 2).sum() / max(((A - a0) ** 2).sum(), 1e-12))
            Z[miss] = (M[miss] - a0) * s + b0
            nuovo.append(Z)
        delta = max(float(np.abs(a - b).max()) for a, b in zip(nuovo, lav))
        lav = nuovo
        if ascolta:
            ascolta({"giro": giro, "delta": delta, "allineate": [np.round(Y, 5).tolist() for Y in al], "consenso": np.round(M, 5).tolist()})
        if delta < 1e-9:
            break
    return al, M, cs


def distanza_procrustes(A: np.ndarray, B: np.ndarray) -> float:
    return float(np.sqrt(((A - B) ** 2).sum()))


def pca(al: list[np.ndarray]) -> dict:
    Z = np.stack([Y.ravel() for Y in al])
    Zc = Z - Z.mean(0)
    U, S, Vt = np.linalg.svd(Zc, full_matrices=False)
    var = S ** 2 / max(len(al) - 1, 1)
    tot = var.sum() or 1.0
    return {"punteggi": (U * S).tolist(), "varianza": (var / tot).tolist(), "carichi": Vt.tolist()}


# ---------------------------------------------------------------- thin-plate spline (Bookstein 1989)
def _U(r2):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(r2 == 0, 0.0, r2 * np.log(r2))


def tps(sorg: np.ndarray, dest: np.ndarray):
    """Restituisce (funzione di mappa, energia di flessione) per la TPS che porta sorg in dest."""
    n = len(sorg)
    d2 = ((sorg[:, None, :] - sorg[None, :, :]) ** 2).sum(-1)
    K = _U(d2)
    P = np.hstack([np.ones((n, 1)), sorg])
    L = np.zeros((n + 3, n + 3))
    L[:n, :n], L[:n, n:], L[n:, :n] = K, P, P.T
    L[:n, :n] += np.eye(n) * 1e-9
    Y = np.zeros((n + 3, 2))
    Y[:n] = dest
    W = np.linalg.solve(L, Y)
    w, a = W[:n], W[n:]
    energia = float(np.trace(w.T @ K @ w))

    def mappa(pt: np.ndarray) -> np.ndarray:
        r2 = ((pt[:, None, :] - sorg[None, :, :]) ** 2).sum(-1)
        return a[0] + pt @ a[1:] + _U(r2) @ w
    return mappa, energia


def griglia_tps(sorg: np.ndarray, dest: np.ndarray, n: int = 14, amplifica: float = 1.0) -> dict:
    """Linee di una griglia regolare sul consenso, deformate verso il documento (per il disegno)."""
    mappa, energia = tps(sorg, sorg + (dest - sorg) * amplifica)
    lo, hi = sorg.min(0), sorg.max(0)
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    xs, ys = np.linspace(lo[0], hi[0], n), np.linspace(lo[1], hi[1], n)
    fine = np.linspace(0, 1, 40)
    linee = []
    for x in xs:
        pts = np.column_stack([np.full(40, x), lo[1] + fine * (hi[1] - lo[1])])
        linee.append(mappa(pts).round(5).tolist())
    for y in ys:
        pts = np.column_stack([lo[0] + fine * (hi[0] - lo[0]), np.full(40, y)])
        linee.append(mappa(pts).round(5).tolist())
    return {"linee": linee, "energia": energia, "riquadro": [lo.tolist(), hi.tolist()]}


# ---------------------------------------------------------------- filogenesi delle copie
_PAROLA = re.compile(r"[a-zà-ù]{2,}")


def _frasi(testo: str, n: int = 8) -> set[int]:
    p = _PAROLA.findall(testo.lower())
    return {hash(" ".join(p[i:i + n])) for i in range(0, max(len(p) - n + 1, 0))}


def filogenesi(testi: dict[str, str], n: int = 8, quota_max: float = 0.34) -> dict:
    """Albero UPGMA dalle frasi rare condivise (presenti in almeno 2 e al più quota_max dei documenti)."""
    from scipy.cluster.hierarchy import linkage, to_tree
    from scipy.spatial.distance import squareform

    ids = list(testi)
    sets = {k: _frasi(v, n) for k, v in testi.items()}
    df = Counter(h for s in sets.values() for h in s)
    tetto = max(2, int(math.floor(quota_max * len(ids))))
    rare = {k: {h for h in s if 2 <= df[h] <= tetto} for k, s in sets.items()}
    m = len(ids)
    D = np.zeros((m, m))
    condivise = {}
    for i in range(m):
        for j in range(i + 1, m):
            a, b = rare[ids[i]], rare[ids[j]]
            inter = len(a & b)
            uni = len(a | b) or 1
            D[i, j] = D[j, i] = 1 - inter / uni
            condivise[f"{ids[i]}|{ids[j]}"] = inter
    if m < 2:
        return {"newick": f"({ids[0]});" if ids else ";", "distanze": D.tolist(), "ids": ids, "fusioni": [],
                "disegno": {"icoord": [], "dcoord": [], "foglie": ids}, "gemelli": [], "frasi_rare": {}}
    Z = linkage(squareform(D, checks=False), method="average")
    radice = to_tree(Z)
    from scipy.cluster.hierarchy import dendrogram
    dn = dendrogram(Z, no_plot=True, labels=ids)
    disegno = {"icoord": dn["icoord"], "dcoord": dn["dcoord"], "foglie": dn["ivl"]}

    def nw(nd, h_padre):
        lung = max(h_padre - nd.dist / 2, 0)
        if nd.is_leaf():
            return f"{ids[nd.id]}:{lung:.4f}"
        return f"({nw(nd.left, nd.dist / 2)},{nw(nd.right, nd.dist / 2)}):{lung:.4f}"
    newick = f"({nw(radice.left, radice.dist / 2)},{nw(radice.right, radice.dist / 2)});"
    # coppie molto vicine: copie dirette o figlie dello stesso antenato
    gemelli = sorted(([ids[i], ids[j], round(float(1 - D[i, j]), 3), condivise[f"{ids[i]}|{ids[j]}"]]
                      for i in range(m) for j in range(i + 1, m) if D[i, j] < 0.7), key=lambda x: -x[2])
    return {"ids": ids, "distanze": D.round(4).tolist(), "fusioni": Z.round(5).tolist(), "newick": newick,
            "frasi_rare": {k: len(v) for k, v in rare.items()}, "gemelli": gemelli[:40], "disegno": disegno, "ngramma": n, "quota_max": quota_max}


# ---------------------------------------------------------------- analisi completa
def analizza(testi: dict[str, str], modelli: dict | None = None, rotazione: bool = False, min_presenti: int = 6,
             ascolta_gpa=None) -> dict:
    modelli = modelli or MODELLI
    # punti omologhi: unione dei modelli, nell'ordine del primo che li contiene
    titoli, chiavi_mod = {}, {}
    for nome, m in modelli.items():
        chiavi_mod[nome] = [k for k, _, _ in m]
        for k, t, _ in m:
            titoli.setdefault(k, t)
    chiavi = []
    for nome, m in modelli.items():
        for i, (k, _, _) in enumerate(m):
            if k not in chiavi:
                prima = m[i - 1][0] if i else None
                chiavi.insert(chiavi.index(prima) + 1 if prima in chiavi else len(chiavi), k)
    modello = [(k, titoli[k], "") for k in chiavi]
    sks = {}
    for k, t in testi.items():
        sks[k] = estrai(k, t, modelli)
        trace.evento("scheletro_doc", id=k, caratteri=len(t), sezioni=len(sks[k].sezioni), omologhi=len(sks[k].presenti), modello=sks[k].modello,
                     implicita=sks[k].implicita, anomalie=[a["tipo"] for a in sks[k].anomalie if a["tipo"] != "sezione senza omologo"])
    validi = [k for k, s in sks.items() if len(s.presenti) >= min_presenti]
    esclusi = {k: len(s.presenti) for k, s in sks.items() if k not in validi}
    # punti omologhi usati: presenti in almeno metà dei documenti validi (gli altri sono rari: si riportano come caratteri)
    freq = Counter(o for k in validi for o in sks[k].presenti)
    usati = [c for c in chiavi if freq[c] >= max(2, len(validi) / 2)]
    out: dict = {"modello": [{"chiave": k, "titolo": t, "frequenza": freq[k], "usato": k in usati,
                              "modelli": [n for n, c in chiavi_mod.items() if k in c]} for k, t, _ in modello],
                 "modelli": {n: Counter(s.modello for s in sks.values())[n] for n in modelli},
                 "rotazione": rotazione, "esclusi": esclusi, "documenti": {}}
    if len(validi) >= 3 and len(usati) >= 3:
        conf = [configurazione(sks[k], usati) for k in validi]
        al, M, cs = gpa(conf, rotazione, ascolta=ascolta_gpa)
        trace.evento("scheletro_gpa", documenti=len(validi), punti=len(usati), rotazione=rotazione)
        P = pca(al)
        dist = [distanza_procrustes(Y, M) for Y in al]
        # allometria: PC1 e distanza dal consenso contro log(lunghezza)
        logn = np.log([sks[k].caratteri for k in validi])
        pc1 = np.array([p[0] for p in P["punteggi"]])

        def _r2(x, y):
            if np.std(x) == 0 or np.std(y) == 0:
                return 0.0, 0.0
            b = np.polyfit(x, y, 1)
            yhat = np.polyval(b, x)
            return float(1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()), float(b[0])
        r2_pc1, b_pc1 = _r2(logn, pc1)
        r2_d, b_d = _r2(logn, np.array(dist))
        # soglia robusta per le forme anomale: mediana + 3·MAD
        d = np.array(dist)
        mad = float(np.median(np.abs(d - np.median(d)))) or 1e-9
        soglia = float(np.median(d) + 3 * 1.4826 * mad)
        out.update({"usati": usati, "consenso": M.round(6).tolist(),
                    "pca": {"varianza": [round(v, 4) for v in P["varianza"][:6]], "carichi": [np.round(c, 4).tolist() for c in P["carichi"][:2]]},
                    "allometria": {"r2_pc1": round(r2_pc1, 3), "pendenza_pc1": round(b_pc1, 4),
                                   "r2_distanza": round(r2_d, 3), "pendenza_distanza": round(b_d, 4)},
                    "soglia_anomala": round(soglia, 4)})
        for i, k in enumerate(validi):
            g = griglia_tps(M, al[i], n=11, amplifica=1.0)
            mancanti = [usati[j] for j in range(len(usati)) if np.isnan(conf[i][j]).any()]
            out["documenti"][k] = {"punteggi": [round(v, 5) for v in P["punteggi"][i][:3]],
                                   "distanza": round(dist[i], 5), "anomala": dist[i] > soglia,
                                   "configurazione": np.round(al[i], 6).tolist(), "mancanti": mancanti,
                                   "griglia": g["linee"], "energia": round(g["energia"], 4), "dimensione_centroide": round(cs[i], 5)}
    for k, s in sks.items():
        doc = out["documenti"].setdefault(k, {})
        doc.update({"caratteri": s.caratteri, "omologhi": len(s.presenti), "modello": s.modello,
                    "sezioni": [{"numero": x.numero, "titolo": x.titolo, "omologo": x.omologo,
                                 "inizio": round(x.inizio / max(s.caratteri, 1), 5), "fine": round(x.fine / max(s.caratteri, 1), 5)}
                                for x in s.sezioni],
                    "omesse": [c for c in chiavi_mod.get(s.modello, chiavi) if c not in s.presenti],
                    "anomalie": s.anomalie})
    trace.evento("scheletro_morfospazio", varianza=out.get("pca", {}).get("varianza", [])[:2],
                 anomale=[k for k, d in out["documenti"].items() if d.get("anomala")])
    # modello induttivo: allineamento multiplo dei titoli, sul corpus intero e per ciascun modello ANAC
    seq = {k: [x.titolo for x in sk.sezioni] for k, sk in sks.items() if len(sk.sezioni) >= min_presenti}
    if len(seq) >= 3:
        ali = allineamento_titoli(seq)
        emerso = {"tutti": {**confronta_con_modelli(ali, sks, modelli), "centro": ali["centro"], "documenti": ali["documenti"],
                            "colonne": [{k: v for k, v in c.items() if k != "membri"} for c in ali["colonne"]]}}
        for nome, m in modelli.items():
            sub = {k: v for k, v in seq.items() if sks[k].modello == nome}
            if len(sub) >= 3:
                a2 = allineamento_titoli(sub)
                emerso[nome] = {**confronta_con_modelli(a2, sks, {nome: m}), "centro": a2["centro"], "documenti": a2["documenti"]}
        out["modello_emerso"] = emerso
        trace.evento("scheletro_allineamento", documenti=len(seq), conservate=len(emerso["tutti"]["righe"]),
                     anac_non_emerse=emerso["tutti"]["anac_non_emerse"])
    out["filogenesi"] = filogenesi(testi)
    trace.evento("scheletro_filogenesi", gemelli=out["filogenesi"]["gemelli"][:5])
    return out


def carica_cartella(cartella: Path, filtro: str = r"disc|discipl|let|invito|all1|all\b|dis\b") -> dict[str, str]:
    """Testi dei documenti di una cartella (.txt/.md, .docx, oppure PDF letti con pdftotext -layout).

    Il filtro è un'espressione sul nome dei file; vuoto = tutti."""
    import subprocess
    testi = {}
    for p in sorted(Path(cartella).iterdir()):
        if not re.search(filtro, p.stem, re.I):
            continue
        k = re.sub(r"^gare_\d{4}__", "", p.stem)
        if p.suffix.lower() in (".txt", ".md"):
            testi[k] = p.read_text(encoding="utf-8", errors="replace")
        elif p.suffix.lower() == ".docx":
            from .schema import titoli_da_docx
            testo, titoli = titoli_da_docx(p)
            # i titoli di Word diventano righe numerate in maiuscolo, come in un PDF
            righe = []
            for t in titoli:
                righe.append((t.inizio, f"\n{t.numero or ''} {t.testo.upper()}\n" if t.livello == 1 else None))
            if titoli:
                parti, prec = [], 0
                for ini, r in righe:
                    parti.append(testo[prec:ini])
                    if r:
                        parti.append(r)
                    prec = ini
                parti.append(testo[prec:])
                testo = "".join(parti)
            testi[k] = testo
        elif p.suffix.lower() == ".pdf" and not p.with_suffix(".txt").exists():
            try:
                r = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(p), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
                out = r.stdout
            except FileNotFoundError:          # senza poppler: pypdf (impaginazione meno fedele, titoli a volte spezzati)
                from pypdf import PdfReader
                out = "\n".join((pg.extract_text(extraction_mode="layout") or "") for pg in PdfReader(str(p)).pages)
            if out.strip():
                testi[k] = out
    return testi


def salva(ris: dict, cartella: Path) -> tuple[Path, Path]:
    from .morfospazio import pagina
    cartella.mkdir(parents=True, exist_ok=True)
    j = cartella / "scheletro.json"
    j.write_text(json.dumps(ris, ensure_ascii=False, indent=1), encoding="utf-8")
    h = cartella / "morfospazio.html"
    h.write_text(pagina(ris), encoding="utf-8")
    return j, h


# ---------------------------------------------------------------- banco di mutazioni per la struttura
def _rinumera(testo: str, s: Sezione, nuovo: int) -> str:
    riga_fine = testo.find("\n", s.inizio)
    riga = testo[s.inizio:riga_fine if riga_fine >= 0 else len(testo)]
    riga2 = re.sub(rf"^(\s*){s.numero}(?=\.|\s)", rf"\g<1>{nuovo}", riga, count=1)
    return testo[:s.inizio] + riga2 + testo[s.inizio + len(riga):]


def muta(testo: str, tipo: str, rng) -> tuple[str, dict] | None:
    """Inietta un difetto di struttura noto. Tipi: salto, doppione, inversione, omissione."""
    testo = unicodedata.normalize("NFC", testo)     # gli offset dello scheletro sono sul testo NFC
    sk = estrai("x", testo)
    sez = [s for s in sk.sezioni if s.omologo]
    if sk.implicita or len(sez) < 6:
        return None
    if tipo == "salto":
        i = int(rng.integers(2, len(sk.sezioni) - 1))
        t = testo
        for s in reversed(sk.sezioni[i:]):      # dalla i-esima in poi, numero + 1
            t = _rinumera(t, s, s.numero + 1)
        return t, {"tipo": "salto di numerazione", "numero": sk.sezioni[i].numero}
    if tipo == "doppione":
        i = int(rng.integers(2, len(sk.sezioni) - 1))
        s = sk.sezioni[i]
        return _rinumera(testo, s, sk.sezioni[i - 1].numero), {"tipo": "numero ripetuto", "numero": sk.sezioni[i - 1].numero}
    if tipo == "inversione":
        # scambia il contenuto di due sezioni omologhe consecutive, lasciando i numeri al loro posto
        cand = [j for j in range(len(sk.sezioni) - 1) if sk.sezioni[j].omologo and sk.sezioni[j + 1].omologo]
        if not cand:
            return None
        j = int(rng.choice(cand))
        a, b = sk.sezioni[j], sk.sezioni[j + 1]
        A, B = testo[a.inizio:a.fine], testo[b.inizio:b.fine]
        A2 = _rinumera(A, Sezione(a.numero, a.titolo, 0), b.numero)
        B2 = _rinumera(B, Sezione(b.numero, b.titolo, 0), a.numero)
        return testo[:a.inizio] + B2 + A2 + testo[b.fine:], {"tipo": "inversione d'ordine", "sezioni": [a.omologo, b.omologo]}
    if tipo == "omissione":
        # toglie una sezione e rinumera le successive: nessun salto, deve risultare una sezione omessa
        i = int(rng.integers(1, len(sk.sezioni) - 1))
        s = sk.sezioni[i]
        if not s.omologo:
            return None
        t = testo
        for x in reversed(sk.sezioni[i + 1:]):
            t = _rinumera(t, x, x.numero - 1)
        t = t[:s.inizio] + t[s.fine:]
        return t, {"tipo": "omissione", "omologo": s.omologo}
    return None


def _rilevato(testo: str, atteso: dict) -> bool:
    sk = estrai("x", testo)
    if atteso["tipo"] == "omissione":
        return atteso["omologo"] not in sk.presenti
    return any(a["tipo"] == atteso["tipo"] for a in sk.anomalie)


def banco(testi: dict[str, str], n: int = 20, seme: int = 7) -> dict:
    """Ricordo (recall) per tipo di difetto e falsi allarmi sui documenti originali."""
    rng = np.random.default_rng(seme)
    base = {k: {a["tipo"] for a in estrai(k, t).anomalie} for k, t in testi.items()}
    esiti: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for tipo in ("salto", "doppione", "inversione", "omissione"):
        for k, t in testi.items():
            for _ in range(n):
                m = muta(t, tipo, rng)
                if not m:
                    continue
                t2, atteso = m
                # un difetto già presente nell'originale non conta come rilevato
                if atteso["tipo"] in base[k]:
                    continue
                esiti[tipo][1] += 1
                esiti[tipo][0] += _rilevato(t2, atteso)
    return {"ricordo": {k: {"rilevati": v[0], "iniettati": v[1], "quota": round(v[0] / v[1], 3) if v[1] else None}
                        for k, v in esiti.items()},
            "originali_con_anomalie": {k: sorted(v - {"sezione senza omologo"}) for k, v in base.items()
                                       if v - {"sezione senza omologo"}}}


# ---------------------------------------------------------------- modello induttivo: allineamento multiplo dei titoli
_VUOTE = set("di del della dei degli delle e ed a al alla ai agli alle da dal dalla in nel nella nei per con su sul sulla il lo la i gli le un una o ad art".split())


def _parole(titolo: str) -> frozenset:
    t = re.sub(r"[^A-Z ]", " ", _norm(titolo))
    return frozenset(w[:6] for w in t.lower().split() if len(w) > 2 and w not in _VUOTE)


def _sim(a: frozenset, b: frozenset) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def _nw(A: list[frozenset], B: list[frozenset], gap: float = -0.25, soglia: float = 0.34) -> list[tuple[int | None, int | None]]:
    """Needleman–Wunsch su due sequenze di titoli: punteggio 2·Jaccard − 1 sopra la soglia, altrimenti −1."""
    n, m = len(A), len(B)
    S = np.zeros((n + 1, m + 1))
    S[:, 0] = np.arange(n + 1) * gap
    S[0, :] = np.arange(m + 1) * gap
    P = np.zeros((n + 1, m + 1), dtype=np.int8)
    P[1:, 0], P[0, 1:] = 1, 2
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            s = _sim(A[i - 1], B[j - 1])
            d = S[i - 1, j - 1] + (2 * s - 1 if s >= soglia else -1.0)
            u, l = S[i - 1, j] + gap, S[i, j - 1] + gap
            S[i, j], P[i, j] = max((d, 0), (u, 1), (l, 2))
    out, i, j = [], n, m
    while i or j:
        p = P[i, j]
        if i and j and p == 0:
            out.append((i - 1, j - 1)); i -= 1; j -= 1
        elif i and (p == 1 or not j):
            out.append((i - 1, None)); i -= 1
        else:
            out.append((None, j - 1)); j -= 1
    return out[::-1]


def allineamento_titoli(sequenze: dict[str, list[str]], occupazione: float = 0.5) -> dict:
    """Allineamento multiplo «a stella» delle sequenze di titoli, senza modello esterno.

    Il centro è la sequenza più simile a tutte le altre; ogni sequenza è allineata al centro; i titoli che il
    centro non ha (inserzioni) sono riuniti per somiglianza nella stessa fessura. Le colonne presenti in almeno
    `occupazione` dei documenti sono i punti omologhi emersi dal corpus.
    """
    ids = [k for k, v in sequenze.items() if v]
    P = {k: [_parole(t) for t in sequenze[k]] for k in ids}

    def punteggio(a, b):
        return sum(_sim(P[a][i], P[b][j]) for i, j in _nw(P[a], P[b]) if i is not None and j is not None)
    somme = {a: sum(punteggio(a, b) for b in ids if b != a) for a in ids}
    centro = max(somme, key=somme.get)
    C = P[centro]
    # colonne: una per titolo del centro, più gruppi di inserzioni in ogni fessura (prima della posizione i)
    colonne = [{"membri": {centro: 0}, "parole": Counter(C[i]), "fessura": i, "inserzione": False} for i in range(len(C))]
    fessure: dict[int, list[dict]] = defaultdict(list)
    for k in ids:
        if k == centro:
            continue
        ultima = -1
        for i, j in _nw(C, P[k]):
            if i is not None:
                ultima = i
                if j is not None:
                    colonne[i]["membri"][k] = j
                    colonne[i]["parole"].update(P[k][j])
            elif j is not None:
                slot = fessure[ultima + 1]
                migliore = max(slot, key=lambda c: _sim(frozenset(c["parole"]), P[k][j]), default=None)
                if migliore and _sim(frozenset(w for w, n in migliore["parole"].items() if n >= 1), P[k][j]) >= 0.34 \
                        and k not in migliore["membri"]:
                    migliore["membri"][k] = j
                    migliore["parole"].update(P[k][j])
                else:
                    slot.append({"membri": {k: j}, "parole": Counter(P[k][j]), "fessura": ultima + 1, "inserzione": True})
    tutte = []
    for i in range(len(C) + 1):
        tutte += sorted(fessure.get(i, []), key=lambda c: np.mean([m / max(len(P[k]), 1) for k, m in c["membri"].items()]))
        if i < len(C):
            tutte.append(colonne[i])
    n = len(ids)
    out = []
    for c in tutte:
        tit = Counter(_norm(sequenze[k][j])[:70] for k, j in c["membri"].items()).most_common(1)[0][0]
        out.append({"titolo": tit, "documenti": len(c["membri"]), "quota": round(len(c["membri"]) / n, 3),
                    "conservata": len(c["membri"]) >= occupazione * n, "inserzione": c["inserzione"],
                    "membri": c["membri"]})
    return {"centro": centro, "colonne": out, "documenti": n,
            "conservate": [c["titolo"] for c in out if c["conservata"]]}


def confronta_con_modelli(ali: dict, sks: dict[str, "Scheletro"], modelli: dict | None = None) -> dict:
    """Per ogni colonna conservata, la sezione ANAC prevalente fra i suoi membri e la sua purezza."""
    modelli = modelli or MODELLI
    righe = []
    for c in ali["colonne"]:
        if not c["conservata"]:
            continue
        omo = Counter()
        for k, j in c["membri"].items():
            s = sks[k].sezioni[j] if j < len(sks[k].sezioni) else None
            omo[s.omologo if s and s.omologo else "—"] += 1
        chiave, n = omo.most_common(1)[0]
        righe.append({"colonna": c["titolo"], "documenti": c["documenti"], "anac": chiave, "purezza": round(n / c["documenti"], 3)})
    trovate = {r["anac"] for r in righe}
    mancanti = {nome: [k for k, _, _ in m if k not in trovate] for nome, m in modelli.items()}
    return {"righe": righe, "anac_non_emerse": mancanti,
            "colonne_senza_anac": [r["colonna"] for r in righe if r["anac"] == "—"]}
