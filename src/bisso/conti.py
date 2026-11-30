"""Somme da ricalcolare: ogni addendo è legato a una citazione verificabile."""
from __future__ import annotations

from dataclasses import dataclass, field

from . import trace
from .modello import Citazione
from .verifica import Impostazioni, cerca


@dataclass
class Conto:
    id: str
    titolo: str
    voci: list[tuple[str, float, Citazione]]
    dichiarato: tuple[str, float, Citazione]
    tolleranza: float = 0.5
    calcolato: float = 0.0
    esito: str = ""

    @classmethod
    def da_dict(cls, x: dict) -> "Conto":
        v = lambda y: (y["etichetta"], float(y["valore"]), Citazione(y["doc"], y["testo"]))
        return cls(x["id"], x["titolo"], [v(y) for y in x["voci"]], v(x["dichiarato"]), float(x.get("tolleranza", 0.5)))

    def esegui(self, docs, imp: Impostazioni) -> "Conto":
        for _, _, c in self.voci + [self.dichiarato]:
            cerca(c, docs, imp, tag=self.id)
        self.calcolato = round(sum(v for _, v, _ in self.voci), 2)
        if not all(c.trovata for _, _, c in self.voci + [self.dichiarato]):
            self.esito = "citazioni non verificate"
        elif abs(self.calcolato - self.dichiarato[1]) <= self.tolleranza:
            self.esito = "torna"
        else:
            self.esito = f"non torna: scarto {self.calcolato - self.dichiarato[1]:+,.2f}"
        trace.evento("conto", id=self.id, titolo=self.titolo, voci=[[e, v] for e, v, _ in self.voci],
                     calcolato=self.calcolato, dichiarato=self.dichiarato[1], esito=self.esito)
        return self

    @property
    def torna(self) -> bool:
        return self.esito == "torna"
