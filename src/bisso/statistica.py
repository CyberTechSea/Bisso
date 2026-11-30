"""Controlli statistici sui numeri riportati in un testo (modalità revisore).

- ricalcolo_p: ricalcola il p-value da t, F, chi2, r, z con i gradi di libertà dichiarati, tenendo conto
  dell'arrotondamento della statistica riportata (logica di statcheck, Nuijten et al. 2016).
- grim: test GRIM (Brown & Heathers 2017) — una media di dati interi su n casi è possibile?
- benford: scarto medio assoluto (MAD) delle prime cifre rispetto alla legge di Benford, soglie di Nigrini.
- benjamini_hochberg: controllo del tasso di falsi allarmi quando si fanno molti controlli insieme.

Ogni esito è una domanda da porre agli autori, non una prova di cattiva condotta.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from scipy import stats

_NUM = r"(-?\d*\.?\d+)"
_PAT = re.compile(
    r"(?P<tipo>t|F|r|z|χ2|chi2|χ²|X2)\s*"
    r"(?:\(\s*(?P<df1>\d+(?:\.\d+)?)\s*(?:,\s*(?P<df2>\d+(?:\.\d+)?))?\s*(?:,\s*N\s*=\s*\d+\s*)?\))?\s*"
    r"=\s*" + _NUM + r"\s*,\s*p\s*(?P<cmp>[<>=≤≥]{1,2})\s*" + _NUM,
    re.IGNORECASE,
)


@dataclass
class TestRiportato:
    testo: str
    tipo: str
    df1: float | None
    df2: float | None
    valore: float
    decimali: int
    confronto: str
    p_riportato: float
    p_min: float = math.nan
    p_max: float = math.nan
    coerente: bool = True
    errore_decisivo: bool = False  # la conclusione a alfa = 0.05 si ribalta


def _p(tipo, v, df1, df2):
    v = abs(v)
    if tipo == "t":
        return 2 * stats.t.sf(v, df1)
    if tipo == "f":
        return stats.f.sf(v, df1, df2)
    if tipo == "z":
        return 2 * stats.norm.sf(v)
    if tipo == "r":
        tt = v * math.sqrt(df1 / max(1e-12, 1 - v * v))
        return 2 * stats.t.sf(tt, df1)
    if tipo == "chi2":
        return stats.chi2.sf(v, df1)
    raise ValueError(tipo)


def estrai_test(testo: str) -> list[TestRiportato]:
    out = []
    for m in _PAT.finditer(testo):
        tipo = m.group("tipo").lower().replace("χ²", "chi2").replace("χ2", "chi2").replace("x2", "chi2")
        val = m.group(4)
        dec = len(val.split(".")[1]) if "." in val else 0
        out.append(TestRiportato(m.group(0), tipo, float(m.group("df1")) if m.group("df1") else None,
                                 float(m.group("df2")) if m.group("df2") else None, float(val), dec,
                                 m.group("cmp").replace("≤", "<=").replace("≥", ">="), float(m.group(6))))
    return out


def ricalcolo_p(t: TestRiportato, alfa: float = 0.05) -> TestRiportato:
    """Coerente se esiste un valore della statistica, compatibile con l'arrotondamento, che dà il p riportato."""
    if t.tipo in ("t", "r", "chi2") and t.df1 is None or t.tipo == "f" and (t.df1 is None or t.df2 is None):
        t.coerente = True
        return t
    h = 0.5 * 10 ** (-t.decimali)
    lo, hi = abs(t.valore) - h, abs(t.valore) + h
    if t.tipo == "r":
        hi = min(hi, 0.999999)
    ps = sorted([_p(t.tipo, max(lo, 0), t.df1, t.df2), _p(t.tipo, hi, t.df1, t.df2)])
    t.p_min, t.p_max = ps
    pdec = 10 ** (-max(1, len(str(t.p_riportato).split(".")[1]) if "." in str(t.p_riportato) else 1))
    if t.confronto in ("=",):
        ok = t.p_min - pdec / 2 <= t.p_riportato <= t.p_max + pdec / 2
    elif t.confronto in ("<", "<="):
        ok = t.p_min < t.p_riportato
    else:
        ok = t.p_max > t.p_riportato
    t.coerente = ok
    if not ok:
        if t.confronto in ("<", "<="):
            sig_riportata = t.p_riportato <= alfa
        elif t.confronto == "=":
            sig_riportata = t.p_riportato < alfa
        else:
            sig_riportata = False
        sig_calcolata = t.p_max < alfa
        t.errore_decisivo = sig_riportata != sig_calcolata
    return t


def grim(media: float | str, n: int, item: int = 1) -> dict:
    """Test GRIM: la media riportata (con i suoi decimali) è ottenibile da una somma intera su n*item valori?"""
    s = str(media)
    dec = len(s.split(".")[1]) if "." in s else 0
    N = n * item
    applicabile = N < 10 ** dec
    m = Decimal(s)
    q = Decimal(1).scaleb(-dec)
    centro = int((m * N).to_integral_value())
    possibile = any((Decimal(k) / N).quantize(q, rounding=ROUND_HALF_UP) == m for k in range(centro - 2, centro + 3))
    return dict(media=s, n=n, item=item, applicabile=applicabile, possibile=possibile if applicabile else None)


_BENFORD = [math.log10(1 + 1 / d) for d in range(1, 10)]


def benford(valori: list[float]) -> dict:
    cifre = []
    for v in valori:
        v = abs(v)
        if v == 0:
            continue
        while v < 1:
            v *= 10
        cifre.append(int(str(v).replace(".", "")[0]))
    n = len(cifre)
    if n == 0:
        return dict(n=0, applicabile=False)
    oss = [cifre.count(d) / n for d in range(1, 10)]
    mad = sum(abs(o - e) for o, e in zip(oss, _BENFORD)) / 9
    giudizio = ("conformità stretta" if mad < 0.006 else "conformità accettabile" if mad < 0.012
                else "conformità marginale" if mad < 0.015 else "non conforme")
    ordini = math.log10(max(abs(v) for v in valori if v) / max(1e-12, min(abs(v) for v in valori if v)))
    return dict(n=n, mad=round(mad, 4), giudizio=giudizio, osservate=[round(x, 3) for x in oss],
                applicabile=n >= 100 and ordini >= 2,
                nota="Valido solo per dati che coprono più ordini di grandezza e non hanno minimi o massimi imposti.")


def benjamini_hochberg(pvalori: list[float], q: float = 0.05) -> list[bool]:
    m = len(pvalori)
    ordine = sorted(range(m), key=lambda i: pvalori[i])
    kmax = 0
    for r, i in enumerate(ordine, start=1):
        if pvalori[i] <= r / m * q:
            kmax = r
    scelti = set(ordine[:kmax])
    return [i in scelti for i in range(m)]
