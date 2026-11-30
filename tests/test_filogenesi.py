"""MP e ML: verifiche esatte su alberi piccoli e recupero di alberi simulati."""
import itertools
import math

import numpy as np

from bisso import filogenesi as F


def _brute_fitch(t, col):
    inter = t.interni_postordine()
    best = 10 ** 9
    for st in itertools.product([0, 1], repeat=len(inter)):
        stati = dict(zip(inter, st))
        for fo in itertools.product(*[[0, 1] if col[i] < 0 else [int(col[i])] for i in range(t.n)]):
            s = dict(enumerate(fo))
            s.update(stati)
            best = min(best, sum(s[v] != s[t.padre[v]] for v in range(2 * t.n - 1) if t.padre[v] >= 0))
    return best


def _brute_sito(t, col):
    inter = t.interni_postordine()
    tot = 0.0
    for st in itertools.product([0, 1], repeat=len(inter)):
        s = dict(zip(inter, st))
        p = 0.5
        for v in range(2 * t.n - 1):
            if t.padre[v] < 0:
                continue
            P = F._P(t.bl[v])
            a = s[t.padre[v]]
            p *= (P[a, 0] + P[a, 1] if col[v] < 0 else P[a, int(col[v])]) if v < t.n else P[a, s[v]]
        tot += p
    return tot


def test_fitch_e_verosimiglianza_esatte():
    rng = np.random.default_rng(5)
    t = F.albero_casuale(5, rng)
    X = F.simula(t, 50, rng)
    X[1, 3] = -1
    pat, w = F.Matrice([f"t{i}" for i in range(5)], X).pattern()
    assert F.fitch(t, F._insiemi_foglie(pat), w) == sum(wi * _brute_fitch(t, pat[:, j]) for j, wi in enumerate(w))
    L = [_brute_sito(t, pat[:, j]) for j in range(pat.shape[1])]
    c0, c1 = _brute_sito(t, np.zeros(5, int)), _brute_sito(t, np.ones(5, int))
    atteso = sum(wi * math.log(x) for wi, x in zip(w, L)) - w.sum() * math.log(1 - c0 - c1)
    assert abs(F.Verosimiglianza(pat, w).lnL(t) - atteso) < 1e-8


def test_radicamento_conserva_bipartizioni_e_verosimiglianza():
    rng = np.random.default_rng(2)
    t = F.albero_casuale(7, rng)
    pat, w = F.Matrice([f"t{i}" for i in range(7)], F.simula(t, 80, rng)).pattern()
    V = F.Verosimiglianza(pat, w)
    for f in range(7):
        r = t.radicato_su(f)
        assert r.bipartizioni() == t.bipartizioni()
        assert abs(V.lnL(r) - V.lnL(t)) < 1e-8
        assert r.figli[r.radice][0] == f


def test_recupero_albero_simulato_e_bootstrap():
    rng = np.random.default_rng(3)
    vero = F.albero_casuale(12, rng, (0.08, 0.25))
    pat, w = F.Matrice([f"t{i}" for i in range(12)], F.simula(vero, 600, rng)).pattern()
    tmp, _ = F.analisi_mp(pat, w, rng, partenze=2)
    tml, _ = F.ricerca_ml(F.Verosimiglianza(pat, w), tmp)
    assert F.rf(tmp.bipartizioni(), vero.bipartizioni()) == 0
    assert F.rf(tml.bipartizioni(), vero.bipartizioni()) == 0
    cm, cl, n = F.bootstrap(pat, w, repliche=6, processi=1)
    assert n == 6 and np.mean([cl.get(s, 0) / n for s in vero.bipartizioni()]) > 0.8


def test_nexus_e_newick():
    M = F.Matrice(["a b", "c", "d", "e"], np.array([[0, 1], [1, -1], [1, 0], [0, 0]], dtype=np.int8), ["x", "y"], ["blocco", "sezione"])
    nx = M.nexus()
    assert "NTAX=4 NCHAR=2" in nx and "'a b'" in nx and "1?" in nx
    t = F.neighbor_joining(F.hamming(M.dati, M.pesi))
    assert t.newick(M.taxa, esterno=2).startswith("('d'")


def test_matrice_caratteri_dal_corpus():
    from bisso import caratteri as C
    comune = "la stazione appaltante si riserva di non procedere all aggiudicazione se nessuna offerta risulti conveniente " * 2
    copia = "il fornitore deve garantire la consegna dei reagenti entro dieci giorni lavorativi dalla richiesta scritta "
    testi = {}
    for i in range(6):
        corpo = "\n".join(f"\n{j + 1}. {t.upper()}\n\n{comune}{copia if i < 3 else ''} testo proprio {i} {j}\n"
                          for j, (_, t, _) in enumerate(__import__('bisso.scheletro', fromlist=['x']).MODELLO_ANAC_2017))
        testi[f"d{i}"] = corpo
    M, info = C.matrice(testi)
    assert info["caratteri"]["blocco"] >= 1 and "[ANAC 1/2017]" in M.taxa
    righe = [list(M.dati[:6, j]) for j, t in enumerate(M.tipi) if t == "blocco"]
    assert [1, 1, 1, 0, 0, 0] in righe
