"""Utilità comuni ai rilevatori: frammenti citabili, numeri all'italiana, date."""
from __future__ import annotations

import re
from datetime import date

MESI = {m: i for i, m in enumerate(["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
                                    "settembre", "ottobre", "novembre", "dicembre"], start=1)}


def frammento(testo: str, a: int, b: int, prima=45, dopo=15) -> str:
    """Pezzo di testo attorno a [a, b) che resta dentro la riga e non spezza le parole: si cita alla lettera."""
    riga_s, riga_e = testo.rfind("\n", 0, a) + 1, testo.find("\n", b)
    riga_e = len(testo) if riga_e < 0 else riga_e
    s, e = max(riga_s, a - prima), min(riga_e, b + dopo)
    while s > riga_s and s < a and not testo[s - 1].isspace():
        s += 1
    while e < riga_e and not testo[e].isspace() and e - b < dopo + 15:
        e += 1
    return re.sub(r"\s+", " ", testo[s:e]).strip()


def esatto(testo: str, a: int, b: int) -> str:
    """Il testo [a, b) con gli spazi compressi (resta trovabile dal verificatore)."""
    return re.sub(r"\s+", " ", testo[a:b]).strip()


def frase(testo: str, pos: int, massimo=400) -> tuple[int, int]:
    """Confini della frase che contiene pos (punto fermo seguito da spazio, o riga vuota)."""
    s = max(testo.rfind(". ", 0, pos), testo.rfind("\n\n", 0, pos), testo.rfind(";", 0, pos))
    s = 0 if s < 0 else s + 1
    e = len(testo)
    for sep in (". ", "\n\n", ";"):
        k = testo.find(sep, pos)
        if 0 <= k < e:
            e = k + 1
    s = max(s, pos - massimo)
    e = min(e, pos + massimo)
    return s, e


def numero(x: str) -> float:
    """'1.367.303,03' -> 1367303.03 ; '0,053' -> 0.053 ; '24, 2' -> 24.2."""
    x = x.replace(" ", "").replace(" ", "")
    if "," in x:
        x = x.replace(".", "").replace(",", ".")
    elif x.count(".") > 1 or re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", x):
        x = x.replace(".", "")
    return float(x)


def decimali(x: str) -> int:
    x = x.strip().replace(" ", "")
    if "," in x:
        return len(x.split(",")[1])
    if "." in x and not re.fullmatch(r"[1-9]\d{0,2}(\.\d{3})+", x):
        return len(x.split(".")[1])
    return 0


_DATA_NUM = re.compile(r"\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b")
_DATA_LETT = re.compile(r"\b(\d{1,2})°?\s+(" + "|".join(MESI) + r")\s+(\d{4})\b", re.I)


def date_in(testo: str):
    """(data, inizio, fine, testo) per ogni data nel testo, in cifre o in lettere."""
    out = []
    for m in _DATA_NUM.finditer(testo):
        g, me, a = map(int, m.groups())
        try:
            out.append((date(a, me, g), m.start(), m.end(), m.group(0)))
        except ValueError:
            pass
    for m in _DATA_LETT.finditer(testo):
        try:
            out.append((date(int(m.group(3)), MESI[m.group(2).lower()], int(m.group(1))), m.start(), m.end(), m.group(0)))
        except ValueError:
            pass
    return sorted(out, key=lambda x: x[1])
