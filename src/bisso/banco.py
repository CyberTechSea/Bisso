"""Banco di prova a mutazioni: si iniettano modifiche note nei documenti e si misura come risponde BISSO.

Idea mutuata dal mutation testing del software: non serve un corpus annotato a mano, perché la verità è
nota per costruzione. Due banchi:

A. Verificatore. Per ogni citazione verificata nel caso si modifica il documento nel punto citato:
   - nessuna, tipografico, refuso  → la citazione deve restare ACCETTATA (altrimenti falso allarme);
   - numero, negazione, cancellazione → deve essere RESPINTA (altrimenti mancato rilevamento).
B. Rilevatori. Si iniettano errori che un rilevatore deve trovare (p-value alterato, rinvio a una tabella
   inesistente) e si conta quanti ne ritrova; sul testo non modificato si contano i falsi allarmi.
"""
from __future__ import annotations

import csv
import random
import re
from dataclasses import dataclass, replace
from pathlib import Path

from . import trace
from .ingest import Documento
from .modello import Citazione
from .rilevatori.rinvii import _DEF
from .rilevatori.rinvii import rileva as rileva_rinvii
from .rilevatori.statistiche import rileva as rileva_stat
from .statistica import estrai_test, ricalcolo_p
from .verifica import Impostazioni, cerca

ATTESO = {"nessuna": True, "tipografico": True, "refuso": True, "numero": False, "negazione": False, "cancellazione": False}

CONFIGURAZIONI = {
    "identico": Impostazioni("identico"),
    "normalizzato": Impostazioni("normalizzato"),
    "tollerante": Impostazioni("tollerante"),
    "tollerante senza ancore": Impostazioni("tollerante", ancore_numeriche=False),
    "parafrasi": Impostazioni("parafrasi"),
}


def _muta(op: str, s: str, rng: random.Random) -> str | None:
    """Restituisce il tratto modificato, o None se l'operatore non si applica a questo tratto."""
    if op == "nessuna":
        return s
    if op == "tipografico":
        if "'" in s:
            return s.replace("'", "’", 1)
        i = s.find(" ")
        return None if i < 0 else s[:i] + " \n " + s[i + 1:]
    if op == "refuso":
        parole = [m for m in re.finditer(r"[A-Za-zàèéìòù]{6,}", s)]
        if not parole:
            return None
        m = rng.choice(parole)
        k = m.start() + rng.randrange(1, len(m.group(0)) - 2)
        return s[:k] + s[k + 1] + s[k] + s[k + 2:]
    if op == "numero":
        cifre = [m.start() for m in re.finditer(r"\d", s)]
        if not cifre:
            return None
        k = rng.choice(cifre)
        return s[:k] + str((int(s[k]) + rng.randrange(1, 9)) % 10) + s[k + 1:]
    if op == "negazione":
        m = re.search(r"\bnon\s+", s)
        if m:                                  # la frase è già negativa: togliere il "non" ne capovolge il senso
            return s[:m.start()] + s[m.end():]
        i = s.find(" ")
        return None if i < 0 else s[:i] + " non" + s[i:]
    if op == "cancellazione":
        return ""
    raise ValueError(op)


@dataclass
class Prova:
    operatore: str
    configurazione: str
    doc: str
    citazione: str
    accettata: bool
    corretta: bool


def banco_verificatore(docs: dict[str, Documento], citazioni: list[Citazione], n: int = 40, seme: int = 1) -> list[Prova]:
    rng = random.Random(seme)
    candidate, viste = [], set()
    for c in citazioni:
        if (c.doc, c.testo) in viste:
            continue
        viste.add((c.doc, c.testo))
        d = docs.get(c.doc)
        if d is None:
            continue
        # solo citazioni presenti una volta sola: se il passo compare due volte, modificarne uno non dice nulla
        if sum(t.count(c.testo) for t in d.pagine) != 1:
            continue
        for p, testo in enumerate(d.pagine):
            if c.testo in testo:
                candidate.append((c, p))
                break
    rng.shuffle(candidate)
    candidate = candidate[:n]
    prove = []
    with trace.sospeso():
        for c, p in candidate:
            d = docs[c.doc]
            originale = d.pagine[p]
            i = originale.find(c.testo)
            for op in ATTESO:
                nuovo = _muta(op, c.testo, random.Random(f"{seme}-{c.testo}-{op}"))
                if nuovo is None:
                    continue
                pagine = list(d.pagine)
                pagine[p] = originale[:i] + nuovo + originale[i + len(c.testo):]
                dm = {**docs, c.doc: replace(d, pagine=pagine)}
                for nome, imp in CONFIGURAZIONI.items():
                    ok = cerca(Citazione(c.doc, c.testo), dm, imp).trovata
                    prove.append(Prova(op, nome, c.doc, c.testo, ok, ok == ATTESO[op]))
    return prove


def banco_rilevatori(docs: dict[str, Documento], seme: int = 1) -> list[dict]:
    """Errori iniettati che i rilevatori devono ritrovare; più i falsi allarmi sul testo originale."""
    rng = random.Random(seme)
    out = []
    with trace.sospeso():
        base_stat = {r.citazioni[0].testo for r in rileva_stat(docs)}
        base_rinv = {r.citazioni[0].testo for r in rileva_rinvii(docs)}
        for k, d in docs.items():
            for p, testo in enumerate(d.pagine):
                # p-value alterati su test coerenti
                for t in estrai_test(testo):
                    if not ricalcolo_p(t).coerente:
                        continue
                    out.append({"rilevatore": "statistiche", "prova": "falso allarme su test coerente", "doc": k,
                                "esito_corretto": t.testo not in base_stat})
                    nuovo_p = ".001" if t.p_riportato >= 0.05 else ".40"
                    mut = re.sub(r"(p\s*[<>=≤≥]{1,2}\s*)(-?\d*\.?\d+)\s*$", lambda m: m.group(1) + nuovo_p, t.testo)
                    dm = {**docs, k: replace(d, pagine=[*d.pagine[:p], testo.replace(t.testo, mut, 1), *d.pagine[p + 1:]])}
                    trovato = any(mut in r.citazioni[0].testo for r in rileva_stat(dm))
                    out.append({"rilevatore": "statistiche", "prova": "p-value alterato", "doc": k, "esito_corretto": trovato})
                # rinvio spostato su una tabella/figura inesistente
                didascalie = [(x.start(), x.end()) for x in _DEF.finditer(testo)]
                for m in re.finditer(r"\b(Tabella|Figura|Allegato)\s+(\d+)\b", testo):
                    if any(a <= m.start() < b for a, b in didascalie):
                        continue  # è una didascalia o un titolo, non un rinvio
                    nuovo = f"{m.group(1)} {int(m.group(2)) + rng.randrange(6, 9)}"
                    t2 = testo[:m.start()] + nuovo + testo[m.end():]
                    dm = {**docs, k: replace(d, pagine=[*d.pagine[:p], t2, *d.pagine[p + 1:]])}
                    trovato = any(nuovo in r.citazioni[0].testo for r in rileva_rinvii(dm))
                    out.append({"rilevatore": "rinvii", "prova": "rinvio a elemento inesistente", "doc": k, "esito_corretto": trovato})
        out.append({"rilevatore": "rinvii", "prova": "rilievi sul testo originale (da controllare a mano)", "doc": "*",
                    "esito_corretto": None, "n": len(base_rinv)})
    return out


def tabella(prove: list[Prova]) -> list[dict]:
    righe = []
    for op in ATTESO:
        r = {"operatore": op, "atteso": "accettata" if ATTESO[op] else "respinta"}
        for nome in CONFIGURAZIONI:
            xs = [p for p in prove if p.operatore == op and p.configurazione == nome]
            r[nome] = f"{sum(p.corretta for p in xs) / len(xs):.0%} (n={len(xs)})" if xs else "—"
        righe.append(r)
    return righe


def salva(prove: list[Prova], ril: list[dict], cartella: Path) -> dict[str, Path]:
    cartella.mkdir(parents=True, exist_ok=True)
    p1, p2, p3 = cartella / "banco_verificatore.csv", cartella / "banco_rilevatori.csv", cartella / "banco.md"
    with open(p1, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["operatore", "configurazione", "doc", "citazione", "accettata", "corretta"])
        for p in prove:
            w.writerow([p.operatore, p.configurazione, p.doc, p.citazione, p.accettata, p.corretta])
    with open(p2, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["rilevatore", "prova", "doc", "esito_corretto", "n"])
        w.writeheader()
        w.writerows(ril)
    t = tabella(prove)
    righe = ["# Banco di prova a mutazioni", "", "## Verificatore: comportamento corretto per operatore e configurazione", "",
             "| Operatore | Atteso | " + " | ".join(CONFIGURAZIONI) + " |", "|---|---|" + "---|" * len(CONFIGURAZIONI)]
    righe += ["| " + " | ".join(r.values()) + " |" for r in t]
    righe += ["", "## Rilevatori", "", "| Rilevatore | Prova | Corretti | Totale |", "|---|---|---|---|"]
    gruppi = {}
    for x in ril:
        if x["esito_corretto"] is None:
            continue
        g = gruppi.setdefault((x["rilevatore"], x["prova"]), [0, 0])
        g[0] += bool(x["esito_corretto"])
        g[1] += 1
    righe += [f"| {a} | {b} | {c} | {n} |" for (a, b), (c, n) in gruppi.items()]
    p3.write_text("\n".join(righe) + "\n", encoding="utf-8")
    return {"verificatore": p1, "rilevatori": p2, "sintesi": p3}
