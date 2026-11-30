"""Aritmetica delle tabelle: righe quantità × prezzo = totale, subtotali e totali di colonna, righe di
scenario che si chiudono con la loro somma («172.000 172.000 … 860.000 €»).

Ogni conto rifatto finisce nel registro dei controlli (conforme o difforme): anche le tabelle giuste lasciano
una traccia. Un totale che non torna con nessuna finestra di righe precedenti diventa un rilievo «da verificare»,
perché il testo estratto da un PDF può aver spezzato o mescolato le righe.
"""
from __future__ import annotations

import re

from ..modello import Citazione, Rilievo

_SOLDI = re.compile(r"(?:€\.?\s*)?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?\s*(?:€|euro\b)|€\.?\s*(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?",
                    re.I)
_TOTALE = re.compile(r"\b(sub\s*-?\s*totale|totale|total|somma)\b", re.I)
_PER_N = re.compile(r"\bper\s+(\d{1,3})\s+(?:sedi|unità|pezzi|anni|mesi|postazioni|utenti)\b", re.I)
_QTA = re.compile(r"(?<![\d.,])(\d{1,4})\s+(?=(?:€\.?\s*)?\d)")
_NUM_RIGA = re.compile(r"(?<![\d,])(\d{1,3}(?:\.\d{3})+)(?:,\d{2})?(?![\d])")


def _val(m) -> float:
    i, c = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
    return float(i.replace(".", "")) + (int(c) / 100 if c else 0)


def _eur(x: float) -> str:
    return f"{x:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    out: list[Rilievo] = []

    def registra(k, cosa, ok, dettaglio):
        if fonti is not None:
            fonti.registra("calcolo", f"{k}: {cosa}", dettaglio, "conforme" if ok else "difforme", k)

    for k, d in docs.items():
        for p in d.pagine:
            righe = p.split("\n")
            importi = [[(_val(m), m) for m in _SOLDI.finditer(r)] for r in righe]
            inizio_blocco = 0
            for i, r in enumerate(righe):
                imp = importi[i]
                # 1. quantità × prezzo unitario = totale (ultimi due importi della riga, quantità subito prima)
                if len(imp) >= 2 and not _TOTALE.search(r):
                    pre = r[:imp[-2][1].start()]
                    mq = re.search(r"(?<![\d.,])(\d{1,4})\s*$", pre)
                    if mq:
                        n, unit, tot = int(mq.group(1)), imp[-2][0], imp[-1][0]
                        ok = abs(n * unit - tot) < 0.51
                        registra(k, f"riga «{r.strip()[:60]}»", ok, f"{n} × {_eur(unit)} = {_eur(n * unit)}; scritto {_eur(tot)}")
                        if not ok:
                            out.append(Rilievo(
                                id=f"AR{len(out) + 1}", tipo="numerica", gravita="media",
                                titolo=f"{k}: {n} × {_eur(unit)} non fa {_eur(tot)}",
                                spiegazione=f"Nella riga il prodotto quantità × prezzo unitario vale {_eur(n * unit)}.",
                                citazioni=[Citazione(k, re.sub(r'\s+', ' ', r.strip()))], origine="rilevatore:aritmetica"))
                # 2. righe di scenario: quattro o più cifre e l'ultima è la loro somma
                nums = [float(m.group(1).replace(".", "")) for m in _NUM_RIGA.finditer(r)]
                if len(nums) >= 4 and re.search(r"€\s*$|euro\s*$", r.strip()) and not _TOTALE.search(r):
                    s = sum(nums[:-1])
                    ok = abs(s - nums[-1]) < 1
                    registra(k, f"somma di riga «{r.strip()[:50]}»", ok, f"somma {_eur(s)}; scritto {_eur(nums[-1])}")
                    if not ok:
                        out.append(Rilievo(
                            id=f"AR{len(out) + 1}", tipo="numerica", gravita="media",
                            titolo=f"{k}: la riga «{r.strip()[:40]}…» non si chiude con la sua somma",
                            spiegazione=f"I valori della riga sommano {_eur(s)}, il totale scritto è {_eur(nums[-1])}.",
                            citazioni=[Citazione(k, re.sub(r'\s+', ' ', r.strip()))], origine="rilevatore:aritmetica"))
                # 3. totali e subtotali di colonna
                if _TOTALE.search(r) and imp:
                    kcol = len(imp)
                    precedenti = [(j, importi[j]) for j in range(inizio_blocco, i)
                                  if importi[j] and not _TOTALE.search(righe[j])]
                    mol = _PER_N.search(r)
                    molt = int(mol.group(1)) if mol else 1
                    esiti = []
                    for c in range(kcol):
                        dichiarato = imp[c][0]
                        col = [x[-kcol + c][0] if len(x) >= kcol else x[-1][0] for _, x in precedenti]
                        trovato = None
                        for a in range(len(col)):            # finestre che finiscono sull'ultima riga
                            s = sum(col[a:]) * molt
                            if abs(s - dichiarato) < 0.51:
                                trovato = (a, s)
                                break
                        esiti.append((dichiarato, trovato, col))
                    if not precedenti:
                        continue
                    ok = all(t is not None for _, t, _ in esiti)
                    det = "; ".join(f"{_eur(dc)}: " + (f"somma di {len(col) - t[0]} righe" + (f" × {molt}" if molt > 1 else "")
                                                       if t else "nessuna sequenza di righe precedenti lo dà")
                                    for dc, t, col in esiti)
                    registra(k, f"totale «{r.strip()[:60]}»", ok, det)
                    if not ok:
                        out.append(Rilievo(
                            id=f"AR{len(out) + 1}", tipo="numerica", gravita="media", certezza="da verificare",
                            titolo=f"{k}: il totale «{re.sub(chr(10), ' ', r.strip())[:50]}» non torna con le righe sopra",
                            spiegazione="Nessuna sequenza di righe immediatamente precedenti somma al totale scritto. "
                                        "Può essere un errore di calcolo o una tabella spezzata nell'estrazione del testo: "
                                        "va guardata la tabella.",
                            citazioni=[Citazione(k, re.sub(r'\s+', ' ', r.strip()))], origine="rilevatore:aritmetica"))
                    inizio_blocco = i + 1
    return out
