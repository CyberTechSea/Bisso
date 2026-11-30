"""Modello dei dati: rilievi, prove, tassonomia delle incoerenze e caso di analisi.

Principio: un rilievo è un'affermazione su uno o più documenti accompagnata da prove controllabili
(citazioni che devono esistere, termini che non devono esistere). Il punteggio globale di "coerenza"
non esiste di proposito: le violazioni critiche non si compensano con una media.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

# ----------------------------------------------------------------- tassonomia
# critico = vincolo non compensabile: un solo caso verificato basta a bloccare il documento
TIPI: dict[str, dict] = {
    "numerica":       {"etichetta": "Incoerenza numerica", "critico": True,  "ordine": 1},
    "contraddizione": {"etichetta": "Contraddizione",      "critico": True,  "ordine": 2},
    "statistica":     {"etichetta": "Statistica riportata", "critico": True, "ordine": 3},
    "citazionale":    {"etichetta": "Fonte citata",        "critico": True,  "ordine": 4},
    "copertura":      {"etichetta": "Requisito non coperto", "critico": True, "ordine": 5},
    "rinvio":         {"etichetta": "Rinvio pendente",     "critico": False, "ordine": 6},
    "clausola":       {"etichetta": "Clausola sfavorevole", "critico": False, "ordine": 7},
    "implicita":      {"etichetta": "Dipendenza implicita", "critico": False, "ordine": 8},
    "terminologica":  {"etichetta": "Terminologia",        "critico": False, "ordine": 9},
    # osservazioni di terzi (corrispondenza, pareri, revisioni) messe alla prova dei documenti:
    # non sono difetti del documento principale, quindi non sono mai critiche
    "osservazione":   {"etichetta": "Osservazione di terzi riscontrata", "critico": False, "ordine": 10},
}
GRAVITA = {"alta": 0, "media": 1, "bassa": 2}

# compatibilità con le categorie del prototipo 0.2
_DA_CATEGORIA = {"incoerenza": "contraddizione", "trappola": "clausola", "mancanza": "copertura",
                 "uscita": "implicita", "conformita": "clausola"}


@dataclass
class Citazione:
    doc: str
    testo: str
    trovata: bool = False
    pagina: int | None = None
    offset: int | None = None       # posizione nel testo normalizzato della pagina
    contesto: str = ""
    quasi: str = ""
    punteggio: float = 0.0
    algoritmo: str = ""
    ancora_numerica: bool = True


@dataclass
class Assenza:
    doc: str
    termine: str
    confermata: bool = False


@dataclass
class ProvaEsterna:
    """Una risposta di una fonte esterna (norme, cataloghi, bibliografia) che regge o smentisce un rilievo.

    `conferma` dice se la risposta conferma l'affermazione del rilievo (es. «la direttiva citata non esiste»).
    La risposta resta in cache con data di consultazione: la prova si ricontrolla offline.
    """
    fonte: str                      # eurlex | normattiva | worms | crossref | ...
    identificativo: str             # CELEX, URN, nome scientifico, DOI
    esito: str                      # testo breve: cosa ha risposto la fonte
    conferma: bool = False
    url: str = ""
    consultata: str = ""
    via: str = ""                   # api | cache | browser | registro


@dataclass
class Rilievo:
    id: str
    tipo: str
    gravita: str
    titolo: str
    spiegazione: str
    citazioni: list[Citazione] = field(default_factory=list)
    assenze: list[Assenza] = field(default_factory=list)
    origine: str = "analista"        # analista | modello | rilevatore:<nome>
    fonte: str = "documenti"         # documenti | esterna
    nota_esterna: str = ""
    obbligatorio: bool = True        # per i requisiti: un requisito facoltativo non è critico
    requisiti: list[str] = field(default_factory=list)  # requisiti toccati (per la matrice di tracciabilità)
    certezza: str = "alta"           # alta | da verificare (rilevatori euristici): solo "alta" può essere critico
    esterne: list[ProvaEsterna] = field(default_factory=list)   # prove da fonti esterne (cache datata)
    principale: bool = True          # tocca il documento principale o un suo allegato (lo imposta l'analisi)

    @property
    def verificato(self) -> bool:
        """Ogni citazione trovata, ogni assenza confermata, ogni prova esterna a conferma.

        Un rilievo che dipende da una fonte esterna senza risposta (offline, errore) resta non verificato.
        """
        if self.fonte == "esterna" and not self.esterne:
            return False
        if not (self.citazioni or self.assenze or self.esterne):
            return False
        return (all(c.trovata for c in self.citazioni) and all(a.confermata for a in self.assenze)
                and all(e.conferma for e in self.esterne))

    @property
    def critico(self) -> bool:
        return (self.verificato and TIPI.get(self.tipo, {}).get("critico", False) and self.obbligatorio
                and self.certezza == "alta" and self.principale)

    @property
    def punteggio_minimo(self) -> float | None:
        return min((c.punteggio for c in self.citazioni), default=None)


def percorso_di_revisione(rilievi: list[Rilievo]) -> list[Rilievo]:
    """Ordine di lavoro: prima i vincoli critici verificati, poi per gravità e tipo; i non verificati in fondo."""
    return sorted(rilievi, key=lambda r: (not r.verificato, not r.critico, GRAVITA.get(r.gravita, 3),
                                          TIPI.get(r.tipo, {}).get("ordine", 99), r.id))


def rilievo_da_dict(x: dict, origine: str = "analista") -> Rilievo:
    tipo = x.get("tipo") or _DA_CATEGORIA.get(x.get("categoria", ""), "contraddizione")
    if tipo not in TIPI:
        raise ValueError(f"tipo di rilievo sconosciuto: {tipo} (ammessi: {', '.join(TIPI)})")
    return Rilievo(
        id=x["id"], tipo=tipo, gravita=x.get("gravita", "media"), titolo=x["titolo"],
        spiegazione=x.get("spiegazione", ""),
        citazioni=[Citazione(c["doc"], c["testo"]) for c in x.get("citazioni", [])],
        assenze=[Assenza(a["doc"], a["termine"]) for a in x.get("assenze", [])],
        origine=x.get("origine", origine), fonte=x.get("fonte", "documenti"),
        nota_esterna=x.get("nota_esterna", ""), obbligatorio=x.get("obbligatorio", True),
        requisiti=x.get("requisiti", []), certezza=x.get("certezza", "alta"),
        esterne=[ProvaEsterna(**e) for e in x.get("esterne", [])],
    )


def rilievo_a_dict(r: Rilievo) -> dict:
    d = asdict(r)
    d.update(verificato=r.verificato, critico=r.critico)
    return d


# ----------------------------------------------------------------- caso
RUOLI = {
    "principale": "Documento principale (oggetto della verifica)",
    "allegato": "Allegato (parte integrante del principale)",
    "versione_precedente": "Versione precedente di un documento del fascicolo",
    "contorno": "Materiale di contorno (corrispondenza, osservazioni, atti collegati)",
    "riferimento": "Riferimento (norme, capitolati, piani, letteratura caricata)",
}


@dataclass
class Caso:
    """Un caso di analisi descritto in un file JSON (nessun codice eseguibile nei casi)."""
    cartella: Path
    titolo: str
    modalita: str                      # singolo | multiplo | revisore
    documenti: dict[str, dict]         # id -> {titolo, file, ruolo, versione_di?, data?, gruppo?}
    rilievi: list[dict] = field(default_factory=list)
    conti: list[dict] = field(default_factory=list)
    requisiti: list[dict] = field(default_factory=list)
    rilevatori: list[str] = field(default_factory=list)
    fonti: dict = field(default_factory=dict)
    medie: list[dict] = field(default_factory=list)       # aggregati da ricontrollare (media complessiva vs sottogruppi)
    errata: list[dict] = field(default_factory=list)      # correzioni dichiarate da verificare nel documento corretto
    parametri: dict = field(default_factory=dict)         # parametri dei rilevatori (es. n dichiarati)

    @classmethod
    def carica(cls, percorso: str | Path) -> "Caso":
        p = Path(percorso)
        f = p / "caso.json" if p.is_dir() else p
        d = json.loads(f.read_text(encoding="utf-8"))
        return cls(cartella=f.parent, titolo=d["titolo"], modalita=d.get("modalita", "multiplo"),
                   documenti=d["documenti"], rilievi=d.get("rilievi", []), conti=d.get("conti", []),
                   requisiti=d.get("requisiti", []), rilevatori=d.get("rilevatori", []), fonti=d.get("fonti", {}),
                   medie=d.get("medie", []), errata=d.get("errata", []), parametri=d.get("parametri", {}))

    def ruolo(self, id_: str) -> str:
        return self.documenti.get(id_, {}).get("ruolo", "principale")

    def per_ruolo(self, *ruoli: str) -> list[str]:
        return [k for k in self.documenti if self.ruolo(k) in ruoli]

    def percorso_doc(self, id_: str) -> Path:
        return self.cartella / self.documenti[id_]["file"]
