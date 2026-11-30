"""Costruzione e prova dei modelli (la parte di calcolo dell'editor nel laboratorio).

Tre modi di partire:
1. da un documento di riferimento (lo schema ufficiale in PDF, DOCX o testo): i suoi titoli di sezione
   diventano le sezioni del modello, ciascuna con un'espressione di partenza;
2. dal corpus: l'allineamento multiplo dei titoli dei documenti (il «modello emerso») propone le sezioni
   che compaiono nella maggior parte dei documenti;
3. a mano.

La prova misura il modello sul corpus prima di usarlo: per ogni sezione quanti documenti la riconoscono, per
ogni documento quante sezioni porta e in che ordine, e i titoli frequenti che nessuna sezione riconosce
(candidati da aggiungere). Un modello che riconosce poco produce morfometria e matrice povere: si vede qui.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from . import libreria
from . import scheletro as S

_VUOTO = libreria.Sezioni([("x", "x", r"(?!)")], nome="vuoto")


def _titoli(testo: str, estrazione: str) -> list[str]:
    if estrazione == "forma":
        from .modelli_piao import titoli_piao
        return [t for _, t in titoli_piao(testo.splitlines())]
    sk = S.estrai("x", testo, {"vuoto": _VUOTO})
    if len(sk.sezioni) >= 3:
        return [x.titolo for x in sk.sezioni]
    return _titoli(testo, "forma")          # titoli senza numero: si riconoscono dalla forma


def _chiave(titolo: str, usate: set[str]) -> str:
    t = re.sub(r"^(?:[\s\d.)\-–:]+|[IVX]{1,4}[.)]\s*)+", "", titolo)
    k = libreria._slug(" ".join(re.findall(r"[A-Za-zÀ-ÿ]{4,}", t)[:2])) or "sezione"
    base, i = k, 2
    while k in usate:
        k, i = f"{base}-{i}", i + 1
    usate.add(k)
    return k


def _bello(titolo: str) -> str:
    t = re.sub(r"\s+", " ", re.sub(r"^[\s\d.)\-–:]+(?=[A-Za-zÀ-ÿ]{2})", "", titolo)).strip()
    return t[:1].upper() + t[1:].lower() if t.isupper() else t


def da_testo(testo: str, estrazione: str = "numerata") -> list[dict]:
    """Sezioni proposte da un documento di riferimento: una per titolo, nell'ordine del documento."""
    usate: set[str] = set()
    out, per_rx = [], {}
    for t in _titoli(testo, estrazione):
        b = _bello(t)
        rx = libreria.espressione(t)
        if not b:
            continue
        if rx in per_rx:                   # lo stesso titolo nel sommario e nel corpo, o spezzato: si tiene il più lungo
            s = per_rx[rx]
            if len(b) > len(s["titolo"]):
                s["titolo"] = b
            continue
        s = {"chiave": _chiave(t, usate), "titolo": b, "riconosci": rx, "_t": t}
        per_rx[rx] = s
        out.append(s)
    if len(out) > 40:
        # un documento lungo ha decine di titoli: si tengono sezioni e sottosezioni di primo e secondo livello
        alti = [s for s in out if re.match(r"\s*(SEZIONE|SOTTOSEZIONE|PARTE|CAPO|TITOLO)\b|\s*\d{1,2}(\.\d{1,2})?\.?\s+\S", s["_t"], re.I)]
        if len(alti) >= 3:
            out = alti
    for s in out:
        s.pop("_t", None)
    return out


def da_corpus(testi: dict[str, str], minimo: float = 0.5) -> list[dict]:
    """Sezioni proposte dal corpus: le colonne conservate dell'allineamento multiplo dei titoli."""
    from .lab import modello_emerso
    m = modello_emerso(testi, minimo)
    if not m:
        return []
    usate: set[str] = set()
    return [{"chiave": _chiave(t, usate), "titolo": t, "riconosci": rx} for _, t, rx in m["Modello emerso"]]


def prova(m: dict, testi: dict[str, str], max_candidati: int = 25) -> dict:
    """Il modello misurato sul corpus."""
    err = libreria.valida(m)
    if err:
        return {"errori": err}
    sez = libreria.sezioni(m)
    chiavi = [k for k, _, _ in sez]
    copertura = Counter()
    documenti = []
    senza = Counter()
    esempio = {}
    for nome, t in testi.items():
        sk = S.estrai(nome, t, {m.get("nome", "modello"): sez})
        presenti = [x.omologo for x in sk.sezioni if x.omologo]
        copertura.update(set(presenti))
        inv = sum(1 for a in sk.anomalie if a["tipo"] == "inversione d'ordine")
        documenti.append({"id": nome, "presenti": presenti, "n": len(set(presenti)), "inversioni": inv,
                          "titoli": len(sk.sezioni)})
        qui = set()
        for x in sk.sezioni:
            if not x.omologo:
                key = _bello(x.titolo).lower()[:70]
                qui.add(key)
                esempio.setdefault(key, x.titolo)
        if getattr(sez, "estrazione", "") == "forma":
            # nei documenti «a forma» le righe senza omologo non entrano tra le sezioni: le si conta a parte
            from .modelli_piao import titoli_piao
            for _, tt in titoli_piao(t.splitlines()):
                if not S._omologo(tt, sez, set()):
                    key = _bello(tt).lower()[:70]
                    qui.add(key)
                    esempio.setdefault(key, tt)
        senza.update(qui)              # un titolo conta una volta per documento
    n = max(len(testi), 1)
    cand = [{"titolo": _bello(esempio[k]), "documenti": c, "riconosci": libreria.espressione(esempio[k])}
            for k, c in senza.most_common() if c >= max(2, n * 0.2)][:max_candidati]
    soglia = 5 if getattr(sez, "estrazione", "") == "forma" else 6
    return {
        "documenti": sorted(documenti, key=lambda d: (-d["n"], d["id"])),
        "sezioni": [{"chiave": k, "titolo": t, "documenti": copertura[k], "quota": round(copertura[k] / n, 3)}
                    for k, t, _ in sez],
        "candidati": cand,
        "utilizzabili": sum(1 for d in documenti if d["n"] >= soglia),
        "soglia": soglia,
        "totale": len(testi),
        "chiavi": chiavi,
    }


_CACHE: dict[tuple, dict[str, str]] = {}


def testi_da(cartella: str, filtro: str = "") -> dict[str, str]:
    """Testi di una cartella, o di un singolo file se `cartella` è un file; tenuti in memoria tra una prova e l'altra."""
    p = Path(cartella).expanduser()
    chiave = (str(p), filtro, p.stat().st_mtime if p.exists() else 0)
    if chiave not in _CACHE:
        if p.is_file():
            _CACHE[chiave] = S.carica_cartella(p.parent, "^" + re.escape(p.stem) + "$")
        else:
            _CACHE[chiave] = S.carica_cartella(p, filtro)
    return _CACHE[chiave]
