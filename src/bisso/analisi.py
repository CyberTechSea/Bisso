"""Orchestrazione di un'analisi: documenti → proposte → verifica → conti → tracciabilità → percorso di revisione."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__, trace
from .aggregati import Media, rilievi as rilievi_medie
from .conti import Conto
from .fonti import Fonti
from .ingest import Documento, carica
from .modello import TIPI, Assenza, Caso, Citazione, Rilievo, percorso_di_revisione, rilievo_a_dict, rilievo_da_dict
from .rilevatori import esegui as esegui_rilevatori
from .tracciabilita import matrice, matrice_documenti
from .verifica import Impostazioni, cerca, verifica


@dataclass
class Risultato:
    caso: Caso
    impostazioni: Impostazioni
    docs: dict[str, Documento]
    rilievi: list[Rilievo]
    conti: list[Conto] = field(default_factory=list)
    celle: dict = field(default_factory=dict)
    matrice_doc: dict = field(default_factory=dict)
    eventi: list[dict] = field(default_factory=list)
    consultazioni: list[dict] = field(default_factory=list)
    versioni: list[dict] = field(default_factory=list)
    medie: list = field(default_factory=list)
    errata: list[dict] = field(default_factory=list)
    ocr: dict = field(default_factory=dict)
    controprova: object = None
    confronti: dict = field(default_factory=dict)

    @property
    def percorso(self) -> list[Rilievo]:
        return percorso_di_revisione(self.rilievi)

    def riepilogo(self) -> dict:
        ver = [r for r in self.rilievi if r.verificato]
        altrove = [r for r in ver if not r.principale and r.certezza == "alta" and r.obbligatorio
                   and TIPI.get(r.tipo, {}).get("critico")]
        stati = {}
        for c in self.consultazioni:
            stati[c["stato"]] = stati.get(c["stato"], 0) + 1
        return {"rilievi": len(self.rilievi), "verificati": len(ver), "critici": sum(r.critico for r in ver),
                "critici_altri_documenti": len(altrove), "osservazioni": sum(r.tipo == "osservazione" for r in ver),
                "fonti": stati,
                "respinti": [r.id for r in self.rilievi if r.fonte == "documenti" and not r.verificato],
                "conti_che_non_tornano": [c.id for c in self.conti if not c.torna]}

    def salva(self, cartella: str | Path) -> dict[str, Path]:
        from .regia import genera as genera_regia
        from .report import scrivi as scrivi_report
        out = Path(cartella)
        out.mkdir(parents=True, exist_ok=True)
        p = {"traccia": out / "traccia.jsonl", "risultati": out / "risultati.json",
             "report": out / "report.html", "regia": out / "regia.html"}
        trace.salva(p["traccia"])
        p["risultati"].write_text(json.dumps({
            "bisso": __version__, "caso": self.caso.titolo, "livello": self.impostazioni.livello,
            "soglia": self.impostazioni.soglia, "ancore_numeriche": self.impostazioni.ancore_numeriche,
            "riepilogo": self.riepilogo(),
            "ruoli": {k: self.caso.ruolo(k) for k in self.docs},
            "documenti": {k: {"titolo": d.titolo, "file": d.percorso.name,
                              "sha256": hashlib.sha256(d.percorso.read_bytes()).hexdigest()} for k, d in self.docs.items()},
            "percorso_di_revisione": [rilievo_a_dict(r) for r in self.percorso],
            "conti": [{"id": c.id, "titolo": c.titolo, "calcolato": c.calcolato, "dichiarato": c.dichiarato[1],
                       "esito": c.esito} for c in self.conti],
            "tracciabilita": [{"requisito": q, "documento": d, "stato": v["stato"]} for (q, d), v in self.celle.items()],
            "fonti_esterne": self.consultazioni,
            "medie": [{"id": m.id, "titolo": m.titolo, "esito": m.esito, "dichiarati": m.dichiarati,
                       "compatibili": [list(x) for x in m.compatibili][:200]} for m in self.medie],
            "errata": [{k: v for k, v in e.items() if k != "rilievo"} for e in self.errata],
            "versioni": self.versioni, "pagine_ocr": self.ocr, "confronti": self.confronti,
            "controprova": ({"riepilogo": self.controprova.riepilogo(), "per_rilievo": self.controprova.per_rilievo,
                             "estrattori": {k: v[1] for k, v in self.controprova.estrattori.items()},
                             "prove": self.controprova.prove} if self.controprova else None),
        }, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        scrivi_report(p["report"], self)
        genera_regia([json.loads(l) for l in p["traccia"].read_text(encoding="utf-8").splitlines()], p["regia"],
                     titolo=self.caso.titolo)
        return p


def analizza(caso: Caso, imp: Impostazioni | None = None, *, rilevatori: list[str] | None = None,
             proposte: str | Path | None = None, proponi: bool = False, consenti_invio: bool = False,
             modello: str = "claude-sonnet-5-5", offline: bool = False, email: str = "",
             controprova: bool = True) -> Risultato:
    imp = imp or Impostazioni()
    trace.avvia()
    trace.evento("avvio", caso=caso.titolo, modalita=caso.modalita, livello=imp.livello, soglia=imp.soglia,
                 ancore=imp.ancore_numeriche, bisso=__version__)
    docs = {}
    for k, meta in caso.documenti.items():
        with trace.cronometro() as cr:
            d = carica(k, meta.get("titolo", k), caso.percorso_doc(k))
        d.sha256 = hashlib.sha256(d.percorso.read_bytes()).hexdigest()
        pn = d.pagine_norm()
        trace.evento("documento", id=k, titolo=d.titolo, file=d.percorso.name, ruolo=meta.get("ruolo", "principale"),
                     versione_di=meta.get("versione_di", ""), data=meta.get("data", ""),
                     pagine=len(pn), caratteri=sum(len(x) + 1 for x in pn) - 1,
                     confini=[sum(len(x) + 1 for x in pn[:i]) for i in range(1, len(pn))],
                     sha256=d.sha256[:16], us=cr.us)
        trace.evento("testo", id=k, pagine=pn, originali=d.pagine)
        docs[k] = d

    # 1. proposte: analista (dal caso), file salvato, modello
    rilievi = [rilievo_da_dict(x) for x in caso.rilievi]
    if proposte:
        rilievi += [rilievo_da_dict(x, "modello") for x in json.loads(Path(proposte).read_text(encoding="utf-8"))]
    if proponi:
        from .proponente import proponi as _proponi
        rilievi += _proponi(docs, caso.modalita, modello, consenti_invio)
    # 2. rilevatori deterministici (quelli con fonti esterne registrano ogni consultazione)
    nomi = caso.rilevatori if rilevatori is None else rilevatori
    cfg = caso.fonti or {}
    fonti = Fonti(cache=caso.cartella / cfg.get("cache", "cache_fonti"), email=email or cfg.get("email", ""),
                  offline=offline or cfg.get("offline", False))
    if nomi:
        rilievi += esegui_rilevatori(nomi, docs, caso=caso, fonti=fonti)
    # 3. verifica (la criticità è relativa al documento principale: la prima prova è l'affermazione contestata)
    prin = set(caso.per_ruolo("principale", "allegato")) or set(docs)

    def marca(lst):
        for r in lst:
            primo = (r.citazioni[0].doc if r.citazioni else r.assenze[0].doc if r.assenze else None)
            r.principale = primo in prin
        return lst
    verifica(marca(rilievi), docs, imp)
    # 2b. errata corrige dichiarate: il testo nuovo deve esserci, il vecchio non più
    esiti_errata = []
    for x in caso.errata:
        r = Rilievo(id=f"ER-{x['id']}", tipo=x.get("tipo", "terminologica"), gravita=x.get("gravita", "media"),
                    titolo=f"{x['doc']}: correzione {x['id']} dichiarata ma non applicata — {x['titolo']}",
                    spiegazione=x.get("spiegazione", "L'errata corrige dichiara una correzione che il documento corretto "
                                      "non contiene: il testo da sostituire è ancora presente."),
                    citazioni=([Citazione(x["doc"], x["vecchio"])] if x.get("vecchio") else [])
                              + [Citazione(c["doc"], c["testo"]) for c in x.get("prove", [])],
                    origine="rilevatore:errata")
        nuovo = Citazione(x["doc"], x["nuovo"]) if x.get("nuovo") else None
        if nuovo:
            cerca(nuovo, docs, imp, tag=f"ERRATA:{x['id']}")
        vecchio_presente = False
        if x.get("vecchio"):
            vv = Citazione(x["doc"], x["vecchio"])
            cerca(vv, docs, imp, tag=f"ERRATA:{x['id']}")
            vecchio_presente = vv.trovata
        applicata = (nuovo is None or nuovo.trovata) and not vecchio_presente
        esiti_errata.append({"id": x["id"], "titolo": x["titolo"], "doc": x["doc"], "applicata": applicata,
                             "nuovo_trovato": nuovo.trovata if nuovo else None, "vecchio_presente": vecchio_presente})
        trace.evento("errata", id=x["id"], titolo=x["titolo"], doc=x["doc"], applicata=applicata)
        if vecchio_presente:
            verifica(marca([r]), docs, imp)
            rilievi.append(r)
    # 4. conti: una somma che non torna diventa un'incoerenza numerica
    conti = [Conto.da_dict(x).esegui(docs, imp) for x in caso.conti]
    extra = [Rilievo(id=f"CO-{c.id}", tipo="numerica", gravita="alta", titolo=f"{c.titolo}: la somma non torna",
                     spiegazione=f"Somma delle voci {c.calcolato:,.2f}, totale dichiarato {c.dichiarato[1]:,.2f}.",
                     citazioni=[x[2] for x in c.voci + [c.dichiarato]], origine="rilevatore:conti")
             for c in conti if c.esito.startswith("non torna")]
    verifica(marca(extra), docs, imp)
    rilievi += extra
    # 4b. medie complessive contro sottogruppi (numerosità implicita)
    medie = [Media.da_dict(x).esegui(docs, imp) for x in caso.medie]
    extra = rilievi_medie(medie)
    verifica(marca(extra), docs, imp)
    rilievi += extra
    # 5. tracciabilità dei requisiti
    celle, mancanti = matrice(caso.requisiti, docs, rilievi, imp)
    verifica(marca(mancanti), docs, imp)
    rilievi += mancanti
    from .ingest import OCR_PAGINE
    from .rilevatori.versioni import REGISTRO as REG_VERSIONI
    from .rilevatori.confronti import REGISTRO as REG_CONFRONTI
    ris = Risultato(caso, imp, docs, rilievi, conti, celle, matrice_documenti(docs, rilievi),
                    consultazioni=list(fonti.consultazioni), versioni=list(REG_VERSIONI) if "versioni" in (nomi or []) else [],
                    medie=medie, errata=esiti_errata,
                    confronti=dict(REG_CONFRONTI) if "confronti" in (nomi or []) else {},
                    ocr={k: OCR_PAGINE[str(d.percorso)] for k, d in docs.items() if str(d.percorso) in OCR_PAGINE})
    # controprova: i risultati rimessi a confronto con i file originali, letti per un'altra strada
    if controprova:
        from .controprova import esegui as esegui_controprova
        ris.controprova = esegui_controprova(ris)
    rie = ris.riepilogo()
    trace.evento("fine", verificati=rie["verificati"], critici=rie["critici"], critici_altrove=rie["critici_altri_documenti"], respinti=rie["respinti"],
                 percorso=[r.id for r in ris.percorso if r.verificato])
    ris.eventi = trace.eventi()
    return ris
