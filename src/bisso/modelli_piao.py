"""Schema del PIAO (DM 30 giugno 2022, n. 132, art. 2–6 e allegato; Linee guida DFP 2025) come punti omologhi.

Le sottosezioni sono i punti omologhi: è al loro livello che i PIAO degli enti si differenziano (ordine,
omissioni, sottosezioni aggiunte come formazione o parità di genere).
"""
from .libreria import carica as _carica

MODELLO_PIAO_2022 = _carica("piao-2022")      # sezioni in bisso/modelli/piao-2022.json
MODELLI_PIAO = {"PIAO DM 132/2022": MODELLO_PIAO_2022}



import re as _re

_NUM = _re.compile(r"^(?:(?:SEZIONE|SOTTOSEZIONE|PARTE|CAPITOLO)(?:\s+DI\s+PROGRAMMAZIONE)?\s*[0-9IVX]+(?:\.[0-9]+)*|[0-9]{1,2}(?:\.[0-9]{1,2}){0,3}\.?|[IVX]{1,4}\.)\s*[:.–—-]?\s*", _re.I)
_RIGA_TABELLA = _re.compile(r"\S {4,}\S")
_PUNTINI = _re.compile(r"\.{4,}|…{2,}|\s{3,}\d{1,3}\s*$|\t\d{1,3}\s*$")


def _forma(s: str):
    """(numerata, maiuscola, testa) se la riga ha forma di titolo, altrimenti None."""
    if not (4 <= len(s) <= 120) or _PUNTINI.search(s):
        return None
    m = _NUM.match(s)
    testa = s[m.end():] if m and m.end() else s
    if _RIGA_TABELLA.search(testa):
        return None
    lettere = [c for c in testa if c.isalpha()]
    if len(lettere) < 5:
        return None
    maiuscola = sum(c.isupper() for c in lettere) >= 0.8 * len(lettere)
    numerata = bool(m and m.end()) and testa[:1].isupper()
    if not (maiuscola or numerata):
        return None
    return numerata, maiuscola, testa


_MEMO: dict[int, list] = {}


def titoli_piao(righe: list[str]) -> list[tuple[int, str]]:
    """Come `_titoli_piao`, ricordando il risultato: l'editor dei modelli prova lo stesso corpus molte volte."""
    k = hash(tuple(righe))
    if k not in _MEMO:
        if len(_MEMO) > 400:
            _MEMO.clear()
        _MEMO[k] = _titoli_piao(righe)
    return list(_MEMO[k])


def _titoli_piao(righe: list[str]) -> list[tuple[int, str]]:
    """Titoli di un PIAO: righe numerate (2.1, «Sezione 3», «Sottosezione 3.3») o tutte maiuscole.

    I PIAO non hanno una numerazione unica: chi numera le sezioni, chi le sottosezioni, chi nulla. Il titolo si
    riconosce dalla forma: riga breve, non indice, non tabella, non frase che continua sotto. Le righe maiuscole
    consecutive si fondono (titolo andato a capo); i gruppi fitti di titoli senza testo in mezzo sono sommari.
    """
    n = len(righe)
    grezzi = []
    i = 0
    while i < n:
        s = righe[i].strip()
        f = _forma(s)
        if not f:
            i += 1
            continue
        numerata, maiuscola, testa = f
        if numerata and not maiuscola:
            nxt = next((righe[j].strip() for j in range(i + 1, min(n, i + 3)) if righe[j].strip()), "")
            if len(testa) > 95 or testa.rstrip().endswith((",", ";")) or " che " in testa or nxt[:1].islower():
                i += 1
                continue
        j = i + 1
        while maiuscola and j < n and j - i < 4:
            t = righe[j].strip()
            g = _forma(t) if t else None
            if not g or g[0] or not g[1]:
                break
            s = f"{s} {t}"
            j += 1
        grezzi.append((i, j, _re.sub(r"\s+", " ", s)))
        i = j
    # sommari: tre o più titoli di fila con al più una riga di testo fra uno e l'altro
    out = []
    for k, (a, b, s) in enumerate(grezzi):
        vicini = 0
        for d in (-2, -1, 1, 2):
            if 0 <= k + d < len(grezzi):
                x, y = (grezzi[k + d], grezzi[k + d + 1]) if d < 0 else (grezzi[k + d - 1], grezzi[k + d])
                testo = sum(1 for r in righe[x[1]:y[0]] if r.strip())
                vicini += testo <= 1
        if vicini >= 3:
            continue
        out.append((a, s))
    return out
