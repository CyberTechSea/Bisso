"""Massimi e minimi impossibili: la disuguaglianza di Samuelson (1968).

Per n osservazioni con media m e deviazione standard campionaria s, nessun valore può distare dalla media
più di s·(n−1)/√n. Un «massimo» riportato oltre quel limite è impossibile per quel n: o il massimo, o la media,
o la deviazione standard, o il numero di osservazioni sono sbagliati. Si tiene conto dell'arrotondamento
(mezza unità dell'ultima cifra) a favore dell'autore. Quando n non è dichiarato si riporta il più piccolo n
compatibile: se supera i campioni dichiarati nel testo, il rilievo diventa una domanda per gli autori.
"""
from __future__ import annotations

import math
import re

from ..modello import Citazione, Rilievo
from ._testo import decimali, esatto, numero

_NUM = r"(\d+(?:,\s?\d+)?)"
_MEDIA_MAX = re.compile(_NUM + r"\s*±\s*" + _NUM + r"[^.;]{0,140}?\b(massim[oa]|minim[oa]|max|min)\b\s*(?:di|pari a|=|:|del)?\s*" + _NUM)
_N_TESTO = re.compile(r"\b(?:totale di|su|di|n\s*=)\s*(\d{1,4})\s+(fasci|ciuffi|campioni|repliche|rizomi|individui|esemplari)", re.I)


def n_minimo(media, sd, estremo, minimo=False, mezza=(0.0, 0.0, 0.0)) -> int | None:
    """Il più piccolo n per cui |estremo − media| ≤ sd·(n−1)/√n, con l'arrotondamento a favore."""
    dist = (media - estremo if minimo else estremo - media) - mezza[0] - mezza[2]
    s = sd + mezza[1]
    if s <= 0:
        return None
    if dist <= 0:
        return 2
    r = dist / s
    n = 2
    while (n - 1) / math.sqrt(n) < r:
        n += 1
        if n > 100000:
            return None
    return n


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    out: list[Rilievo] = []
    par = (caso.parametri if caso is not None else {}) or {}
    for k, d in docs.items():
        dich = par.get("n", {}).get(k) if isinstance(par.get("n"), dict) else par.get("n")
        n_testo = sorted({int(x) for x, _ in _N_TESTO.findall(d.testo)})
        for ip, p in enumerate(d.pagine, 1):
            for m in _MEDIA_MAX.finditer(p):
                mu, sd, tipo, est = m.group(1), m.group(2), m.group(3).lower(), m.group(4)
                mezza = tuple(0.5 * 10 ** -decimali(x) for x in (mu, sd, est))
                minimo = tipo.startswith("min")
                nmin = n_minimo(numero(mu), numero(sd), numero(est), minimo, mezza)
                if nmin is None or nmin <= 2:
                    continue
                riferimento = dich or (max(n_testo) if n_testo else None)
                if riferimento is None or nmin <= riferimento:
                    continue
                cert = "alta" if dich else "da verificare"
                out.append(Rilievo(
                    id=f"SM{len(out) + 1}", tipo="statistica", gravita="alta" if dich else "media", certezza=cert,
                    titolo=f"{k}: {tipo} {est} impossibile con media {mu} ± {sd} se n ≤ {riferimento}",
                    spiegazione=f"Per la disuguaglianza di Samuelson servono almeno n = {nmin} osservazioni perché un "
                                f"{tipo} di {est} sia compatibile con media {mu} e deviazione standard {sd} "
                                f"(arrotondamenti a favore). " + (f"Numero dichiarato nel caso: {dich}." if dich else
                                f"Numeri di campioni trovati nel testo: {', '.join(map(str, n_testo))}. Se la statistica è "
                                "calcolata su unità diverse (es. segmenti annuali invece di fasci) può essere corretta: va chiesto."),
                    citazioni=[Citazione(k, esatto(p, m.start(), m.end()))], origine="rilevatore:samuelson"))
    return out
