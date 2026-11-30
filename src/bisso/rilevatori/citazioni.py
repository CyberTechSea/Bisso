"""Citazioni autore-anno contro la bibliografia dello stesso documento, e DOI della bibliografia contro Crossref.

- citata nel testo ma assente dalla bibliografia → rinvio pendente;
- in bibliografia ma mai citata → nota terminologica (bassa);
- DOI che non esiste, o con anno o primo autore diversi da quelli registrati → fonte citata (da verificare).
"""
from __future__ import annotations

import re
import unicodedata

from ..modello import Citazione, ProvaEsterna, Rilievo
from ._testo import esatto

_COGN = r"[A-Z][A-Za-zÀ-ÿ'’\-]+(?:\s(?:de|De|van|Van|von|di|Di|da|Da|del|Del)\s[A-Z][A-Za-zÀ-ÿ'’\-]+)?"
_CIT = re.compile(r"\b(" + _COGN + r")(?:\s+(?:et\s+al\.?|and|&|e)\s*(?:" + _COGN + r")?)?,?\s*\(?\s*((?:19|20)\d{2})[a-z]?\b")
_TITOLO_BIB = re.compile(r"^\s*\d*\.?\s*(BIBLIOGRAFIA|Bibliografia|RIFERIMENTI BIBLIOGRAFICI|Riferimenti bibliografici|"
                         r"REFERENCES|References|Literature cited)\s*$", re.M)
_VOCE = re.compile(r"^\s{0,3}(" + _COGN + r"),?\s+(?:[A-Z]\.|[A-Z][a-z]+,)")
_ANNO = re.compile(r"\b((?:19|20)\d{2})[a-z]?\b")
_DOI = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+?)(?=[.,;]?(?:\s|$))")
_NON_AUTORI = {"Tabella", "Figura", "Fig", "Tab", "Direttiva", "Legge", "Decreto", "Prot", "Art", "Allegato", "Scheda",
               "Regione", "Delibera", "Convenzione", "Protocollo", "Sentenza", "Causa", "Linee", "Strategia",
               "Comune", "Dlgs", "Classif", "Rev", "Maggio", "Giugno", "Luglio", "Agosto", "Settembre", "Ottobre",
               "Novembre", "Dicembre", "Gennaio", "Febbraio", "Marzo", "Aprile", "Stazione", "Isola", "Ischia",
               "Firmato", "Classe", "Frana", "Zona", "Water", "Marine", "Monitoraggio", "Analisi", "Relazione",
               "Commessa", "Carta", "Habitat", "Lgs", "Decreto Legislativo", "Rete", "Release", "Natura"}


def _chiave(c: str) -> str:
    c = unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", c.split()[-1] if " " in c and c.split()[0].islower() else c.split()[0])


def _bibliografia(testo: str):
    m = None
    for m in _TITOLO_BIB.finditer(testo):
        pass
    if not m:
        return None, []
    corpo = testo[m.end():]
    voci, cur = [], None
    for riga in corpo.split("\n"):
        if _VOCE.match(riga) and _ANNO.search(riga + " "):
            cur = [riga]
            voci.append(cur)
        elif _VOCE.match(riga):
            cur = [riga]
            voci.append(cur)
        elif cur is not None:
            cur.append(riga)
    out = []
    for v in voci:
        t = " ".join(x.strip() for x in v)
        t = re.sub(r"(10\.\d{4,9}/\S*-)\s+(\S)", r"\1\2", t)      # DOI spezzato a fine riga
        a = _ANNO.search(t)
        if a:
            out.append({"autore": _VOCE.match(v[0]).group(1), "anno": a.group(1), "testo": t,
                        "riga": v[0].strip(), "doi": (_DOI.search(t).group(1).rstrip(".") if _DOI.search(t) else None)})
    return m.start(), out


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    out: list[Rilievo] = []
    tutti_doi = []
    for k, d in docs.items():
        testo = d.testo
        inizio, voci = _bibliografia(testo)
        if not voci or len(voci) < 3:
            continue
        corpo = testo[:inizio]
        bib = {(_chiave(v["autore"]), v["anno"]): v for v in voci}
        citate = {}
        for m in _CIT.finditer(corpo):
            aut, anno = m.group(1), m.group(2)
            if aut in _NON_AUTORI or aut.isupper() or len(aut) < 3:
                continue
            citate.setdefault((_chiave(aut), anno), m)
        cognomi_bib = {c for c, _ in bib}
        for (c, anno), m in citate.items():
            if (c, anno) in bib:
                continue
            if c not in cognomi_bib and not re.search(r"et\s+al|and|&|\(", m.group(0)):
                continue                       # «Ischia 2022» non è una citazione
            out.append(Rilievo(
                id=f"CB{len(out) + 1}", tipo="rinvio", gravita="media",
                titolo=f"{k}: citazione «{m.group(0).strip(' (')}» senza voce in bibliografia",
                spiegazione="Il testo cita un lavoro (autore e anno) che non compare nella bibliografia del documento."
                            + (" In bibliografia c'è lo stesso autore con anni diversi: "
                               + ", ".join(sorted(a for cc, a in bib if cc == c)) + "." if c in cognomi_bib else ""),
                citazioni=[Citazione(k, esatto(corpo, m.start(), m.end()))], origine="rilevatore:citazioni",
                certezza="da verificare" if c in cognomi_bib else "alta"))
        for (c, anno), v in bib.items():
            if (c, anno) not in citate:
                out.append(Rilievo(
                    id=f"CB{len(out) + 1}", tipo="terminologica", gravita="bassa",
                    titolo=f"{k}: voce bibliografica {v['autore']} {anno} mai citata nel testo",
                    spiegazione="La voce è in bibliografia ma nessuna citazione autore-anno del testo la richiama.",
                    citazioni=[Citazione(k, v["riga"])], assenze=[], origine="rilevatore:citazioni"))
            if v["doi"]:
                tutti_doi.append((k, v))
    if tutti_doi and fonti is not None:
        ris = fonti.crossref_molti([v["doi"] for _, v in tutti_doi])
        for k, v in tutti_doi:
            doi = v["doi"].lower()
            url = f"https://doi.org/{doi}"
            rec = ris["voci"].get(doi)
            if rec is None:
                fonti.registra("crossref", doi, "fonte non raggiunta e DOI non in cache", "non consultata", k, url)
                continue
            x, cons, via = rec["dati"], rec["consultata"], rec.get("via", "")
            if not rec["presente"]:
                fonti.registra("crossref", doi, "DOI non registrato", "difforme", k, url, cons, via)
                out.append(Rilievo(
                    id=f"CB{len(out) + 1}", tipo="citazionale", gravita="media", certezza="da verificare",
                    titolo=f"{k}: DOI {doi} non trovato in Crossref", citazioni=[Citazione(k, v["riga"])],
                    spiegazione="Il DOI non risulta registrato presso Crossref (potrebbe essere di un'altra agenzia, es. DataCite).",
                    origine="rilevatore:citazioni", fonte="esterna",
                    esterne=[ProvaEsterna("crossref", doi, "non registrato", True, url, cons, via)]))
                continue
            diff = []
            if x["anno"] and abs(int(x["anno"]) - int(v["anno"])) > 1:
                diff.append(f"anno {x['anno']} (citato {v['anno']})")
            if x["primo_autore"] and _chiave(x["primo_autore"]) != _chiave(v["autore"]):
                diff.append(f"primo autore {x['primo_autore']} (citato {v['autore']})")
            fonti.registra("crossref", doi, f"{x['primo_autore']} {x['anno']}, {x['rivista']} {x['volume']}: {x['pagine']}",
                           "difforme" if diff else "conforme", k, url, cons, via,
                           "; ".join(diff) or ("anno online diverso dal cartaceo" if str(x["anno"]) != v["anno"] else ""))
            if diff:
                out.append(Rilievo(
                    id=f"CB{len(out) + 1}", tipo="citazionale", gravita="media",
                    titolo=f"{k}: il DOI {doi} rimanda a un lavoro diverso dalla voce citata",
                    spiegazione="Crossref registra per questo DOI: " + "; ".join(diff) + ".",
                    citazioni=[Citazione(k, v["riga"])], origine="rilevatore:citazioni", fonte="esterna",
                    esterne=[ProvaEsterna("crossref", doi, "; ".join(diff), True, url, cons, via)]))
    return out
