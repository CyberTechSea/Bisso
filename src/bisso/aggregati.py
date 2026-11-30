"""Medie complessive contro medie dei sottogruppi: quale numerosità rende i conti coerenti?

Dati i valori arrotondati della media complessiva e delle medie dei sottogruppi, si cercano le numerosità
intere (n1, n2, …) per cui la media pesata, con tutti gli arrotondamenti a favore, ricade nell'intervallo
della complessiva. È un'estensione di GRIM ai dati aggregati: non dice quale valore sia sbagliato, dice quali
numerosità sono compatibili. Se quella dichiarata non lo è, e un'altra sì per più medie insieme, il testo
sta dichiarando un n diverso da quello usato nei calcoli.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field

from . import trace
from .modello import Citazione, Rilievo
from .rilevatori._testo import decimali, numero
from .verifica import Impostazioni, cerca


@dataclass
class Media:
    id: str
    titolo: str
    complessiva: tuple[str, Citazione]
    parti: list[tuple[str, Citazione]]
    dichiarati: list[int]
    gruppo: str = ""
    compatibili: list[tuple[int, ...]] = field(default_factory=list)
    esito: str = ""

    @classmethod
    def da_dict(cls, x):
        c = lambda y: (str(y["valore"]), Citazione(y["doc"], y["testo"]))
        return cls(x["id"], x["titolo"], c(x["complessiva"]), [c(y) for y in x["parti"]], x.get("n_dichiarati", []),
                   x.get("gruppo", ""))

    def esegui(self, docs, imp: Impostazioni, nmax=30):
        for _, cit in [self.complessiva] + self.parti:
            cerca(cit, docs, imp, tag=f"MEDIA:{self.id}")
        v, dv = numero(self.complessiva[0]), 0.5 * 10 ** -decimali(self.complessiva[0])
        parti = [(numero(x), 0.5 * 10 ** -decimali(x)) for x, _ in self.parti]
        candidati = (itertools.product(range(1, nmax + 1), repeat=len(parti)) if len(parti) <= 3 else
                     [tuple(self.dichiarati or [1] * len(parti)), tuple([1] * len(parti))])
        for ns in candidati:
            tot = sum(ns)
            lo = sum(n * (p - d) for n, (p, d) in zip(ns, parti)) / tot
            hi = sum(n * (p + d) for n, (p, d) in zip(ns, parti)) / tot
            if hi >= v - dv and lo <= v + dv:
                self.compatibili.append(ns)
        ok_dich = tuple(self.dichiarati) in self.compatibili if self.dichiarati else None
        uguali = tuple([1] * len(parti)) in self.compatibili
        self.esito = ("numerosità dichiarata compatibile" if ok_dich else
                      "numerosità dichiarata NON compatibile" if ok_dich is False else
                      "media semplice compatibile" if uguali else "media semplice non compatibile")
        trace.evento("media", id=self.id, titolo=self.titolo, complessiva=self.complessiva[0],
                     parti=[x for x, _ in self.parti], dichiarati=self.dichiarati, esito=self.esito,
                     compatibili=[list(x) for x in self.compatibili if sum(x) <= 2 * sum(self.dichiarati or [10])][:40])
        return self


def rilievi(medie: list[Media]) -> list[Rilievo]:
    """Un rilievo per gruppo: quali medie tornano con le numerosità dichiarate, quali no, e con quali n tornano."""
    out, gruppi = [], {}
    for m in medie:
        gruppi.setdefault(m.gruppo or m.id, []).append(m)
    for g, ms in gruppi.items():
        if not all(all(c.trovata for _, c in [m.complessiva] + m.parti) for m in ms):
            continue
        dich = tuple(ms[0].dichiarati) if ms[0].dichiarati else None
        ko = [m for m in ms if m.dichiarati and tuple(m.dichiarati) not in m.compatibili]
        ok = [m for m in ms if m.dichiarati and tuple(m.dichiarati) in m.compatibili]
        if not ko:
            continue
        def vicine(m):
            return sorted(m.compatibili, key=lambda x: (abs(sum(x) - sum(dich)), sum(abs(a - b) for a, b in zip(x, dich))))[:2]
        conteggio = {}
        for m in ko:
            for x in vicine(m)[:1]:
                conteggio[x] = conteggio.get(x, 0) + 1
        dominante = max(conteggio.items(), key=lambda kv: kv[1]) if conteggio else None
        spieg = (f"Con le numerosità dichiarate {list(dich)} (n = {sum(dich)}) non tornano {len(ko)} medie su {len(ms)}: "
                 + "; ".join(f"{m.titolo} {m.complessiva[0]} → " + (
                     ", ".join(f"torna con {list(x)}" for x in vicine(m)) if vicine(m) and sum(vicine(m)[0]) <= 1.5 * sum(dich)
                     else "nessuna numerosità vicina a quella dichiarata" + (f" (la più vicina: {list(vicine(m)[0])})" if vicine(m) else "")
                     + ": probabile calcolo diverso o valore da ricontrollare") for m in ko) + ". ")
        if ok:
            spieg += ("Tornano invece con le numerosità dichiarate: " + "; ".join(f"{m.titolo} {m.complessiva[0]}" for m in ok)
                      + ". Nello stesso insieme di dati convivono numerosità diverse. ")
        spieg += ("Il confronto tiene conto di tutti gli arrotondamenti a favore. Non dice quale valore sia sbagliato: "
                  "dice con quale n sono state calcolate le medie. Va chiesto agli autori.")
        titolo = f"{len(ko)} medie su {len(ms)} non tornano con n = {sum(dich)} dichiarato"
        if dominante and dominante[1] >= 2:
            titolo += f"; {dominante[1]} tornano con {list(dominante[0])} (n = {sum(dominante[0])})"
        elif dominante:
            titolo += f"; torna con {list(dominante[0])} (n = {sum(dominante[0])})"
        out.append(Rilievo(
            id=f"MG-{g}", tipo="statistica", gravita="media", certezza="da verificare",
            titolo=titolo,
            spiegazione=spieg,
            citazioni=[c for m in ko for _, c in [m.complessiva] + m.parti],
            origine="rilevatore:aggregati"))
    return out
