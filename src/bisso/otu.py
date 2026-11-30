"""Codici uniformi per le foglie (OTU): categoria + anno o numero progressivo, colori per categoria, tabella."""
from __future__ import annotations

import re
from pathlib import Path

TAVOLOZZA = ["#4fd1e0", "#ffb547", "#c79bff", "#6fdc8c", "#ff7a70", "#f29ad8", "#9ab6ff", "#e8d36a", "#7fe0c8", "#ff9f5a",
             "#b5e48c", "#e0a8ff", "#5fb3ff", "#ffd1a8", "#a0f0e0", "#ff8fb1", "#d4c26a", "#8fd3ff", "#ffbf69", "#cdb4db"]


def anni_da_cartella(cartella: Path) -> dict[str, str]:
    """Anno per documento dal nome del file (gare_2021__..., PIAO 2025-2027, ...)."""
    out = {}
    for p in Path(cartella).iterdir():
        k = re.sub(r"^gare_\d{4}__", "", p.stem)
        m = re.search(r"gare_(20\d\d)__", p.stem) or re.search(r"(20\d\d)", p.stem)
        if m:
            out[k] = m.group(1)
    return out


def categoria(nome: str) -> str:
    if nome.startswith("["):
        return "MODELLO"
    t = re.split(r"[_\-\s]", nome)[0].upper()
    return re.sub(r"\d+$", "", t) or t


def etichette(taxa: list[str], anni: dict[str, str] | None = None, categorie: dict[str, str] | None = None) -> dict[str, dict]:
    anni = anni or {}
    cat = {t: (categorie or {}).get(t) or categoria(t) for t in taxa}
    ordine = sorted(set(cat.values()) - {"MODELLO"})
    colori = {c: TAVOLOZZA[i % len(TAVOLOZZA)] for i, c in enumerate(ordine)}
    colori["MODELLO"] = "#8a9aa2"
    out, conta = {}, {}
    usati = set()
    for t in sorted(taxa, key=lambda x: (cat[x], anni.get(x, ""), x)):
        c = cat[t]
        a = anni.get(t) or (re.search(r"(20\d\d)", t).group(1) if re.search(r"(20\d\d)", t) else "")
        if c == "MODELLO":
            m = re.search(r"(\d{4})\]?$", t)
            codice = "M" + (m.group(1)[-2:] if m else str(len(usati)))
        elif a and re.search(r"20\d\d\D20\d\d", t):           # un documento per anno (PIAO): ENTE-AA
            codice = f"{c}-{a[-2:]}"
        else:
            conta[c] = conta.get(c, 0) + 1
            codice = f"{c}{conta[c]:02d}"
        base, k = codice, 2
        while codice in usati:
            codice, k = f"{base}{chr(96 + k)}", k + 1
        usati.add(codice)
        out[t] = {"codice": codice, "categoria": c, "anno": a, "colore": colori[c]}
    return out
