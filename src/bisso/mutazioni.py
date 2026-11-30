"""Banco a mutazioni: misura quanti errori il motore di confronto trova davvero.

Come nel mutation testing del software: si prende un fascicolo vero, si altera un valore alla volta nel
documento principale (un importo, una data, una durata...), si rilancia il confronto e si guarda se un rilievo
cita proprio il valore alterato. Il fascicolo originale non si tocca: le mutazioni avvengono in memoria.

Tre numeri, tutti verificabili rilanciando con lo stesso seme:
  falsi allarmi   rilievi sul fascicolo originale (andrebbero letti uno per uno: veri problemi o rumore);
  scoperte        mutazioni trovate / mutazioni fatte, su valori scelti a caso, senza guardare se il motore
                  li aveva allineati (è la misura onesta: un valore che compare una volta sola non si può
                  smentire confrontando documenti, e la misura lo dice);
  copertura       quota dei valori del principale che hanno almeno un riscontro in un altro documento:
                  è il tetto delle scoperte possibili con il solo confronto tra documenti.
"""
from __future__ import annotations

import copy
import random
import re
from dataclasses import dataclass, field
from datetime import date, timedelta

import importlib

cf = importlib.import_module("bisso.rilevatori.confronti")   # il modulo (il pacchetto esporta la funzione)


@dataclass
class Mutazione:
    doc: str
    pagina: int
    tipo: str
    prima: str
    dopo: str
    citazione: str
    trovata: bool = False
    riscontro: bool = False     # il valore originale aveva un riscontro concorde in un altro documento
    rilievo: str = ""


@dataclass
class EsitoBanco:
    falsi_allarmi: list = field(default_factory=list)
    mutazioni: list[Mutazione] = field(default_factory=list)
    valori_principale: int = 0
    con_riscontro: int = 0

    def riepilogo(self) -> dict:
        n = len(self.mutazioni)
        t = sum(m.trovata for m in self.mutazioni)
        r = [m for m in self.mutazioni if m.riscontro]
        return {"rilievi_sul_originale": len(self.falsi_allarmi), "mutazioni": n, "trovate": t,
                "scoperte": round(t / n, 3) if n else None,
                "mutazioni_con_riscontro": len(r), "trovate_con_riscontro": sum(m.trovata for m in r),
                "scoperte_con_riscontro": round(sum(m.trovata for m in r) / len(r), 3) if r else None,
                "valori_principale": self.valori_principale, "con_riscontro": self.con_riscontro,
                "copertura": round(self.con_riscontro / self.valori_principale, 3) if self.valori_principale else None}


def _muta_numero(s: str, rng: random.Random) -> str:
    """Cambia la prima cifra significativa (45.500 -> 65.500, 10 -> 30): un errore grosso, non di arrotondamento."""
    m = re.search(r"[1-9]", s)
    if not m:
        m = re.search(r"\d", s)
    d = int(s[m.start()])
    nuovo = rng.choice([x for x in range(1, 10) if abs(x - d) >= 2])
    return s[:m.start()] + str(nuovo) + s[m.end():]


def _muta_data(s: str, rng: random.Random) -> str:
    """Sposta il giorno di una settimana o più, mantenendo il formato."""
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        d = date(int(m[1]), int(m[2]), int(m[3])) + timedelta(days=rng.choice([7, 9, 14, -7, -10]))
        return s[:m.start()] + d.isoformat() + s[m.end():]
    m = re.search(r"(?<!\d)(\d{1,2})(?=\D)", s)
    if m:
        g = int(m[1])
        g2 = ((g + rng.choice([7, 9, 11]) - 1) % 28) + 1
        return s[:m.start()] + (f"{g2:02d}" if len(m[1]) == 2 else str(g2)) + s[m.end():]
    return _muta_numero(s, rng)


def esegui(docs: dict, caso=None, n: int = 40, seme: int = 1, tipi=("importo", "percentuale", "quantita", "durata",
                                                                       "data", "conteggio", "parametro")) -> EsitoBanco:
    rng = random.Random(seme)
    ris = EsitoBanco()
    ris.falsi_allarmi = cf.rileva(docs, caso=caso)
    affs, coppie, _ = cf.allinea(docs, caso)
    principali = set(caso.per_ruolo("principale")) if caso is not None else {next(iter(docs))}
    con_riscontro = set()
    for i, j, s, e in coppie:
        if e == "concordi" and affs[i].doc != affs[j].doc:
            con_riscontro.update((i, j))
    candidati = [i for i, a in enumerate(affs) if a.doc in principali and a.tipo in tipi]
    ris.valori_principale = len(candidati)
    ris.con_riscontro = sum(i in con_riscontro for i in candidati)
    scelti = rng.sample(candidati, min(n, len(candidati)))
    for i in scelti:
        a = affs[i]
        pag = docs[a.doc].pagine[a.pagina - 1]
        if pag[a.inizio:a.fine] != a.testo_valore and re.sub(r"\s+", " ", pag[a.inizio:a.fine]) != a.testo_valore:
            continue
        originale = pag[a.inizio:a.fine]
        nuovo = _muta_data(originale, rng) if a.tipo == "data" else _muta_numero(originale, rng)
        mut = Mutazione(a.doc, a.pagina, a.tipo, originale, nuovo, a.citazione, riscontro=i in con_riscontro)
        d2 = copy.copy(docs[a.doc])
        d2.pagine = list(d2.pagine)
        d2.pagine[a.pagina - 1] = pag[:a.inizio] + nuovo + pag[a.fine:]
        docs2 = {**docs, a.doc: d2}
        # il rilievo deve citare il tratto mutato, nel documento mutato
        for r in cf.rileva(docs2, caso=caso):
            if any(c.doc == a.doc and nuovo.strip() in c.testo for c in r.citazioni):
                mut.trovata, mut.rilievo = True, r.titolo
                break
        ris.mutazioni.append(mut)
    return ris
