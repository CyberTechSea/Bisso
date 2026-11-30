"""Requisiti di partecipazione nei disciplinari di gara, contro l'art. 100 del d.lgs. 36/2023 e la prassi ANAC.

Non misura quanto un disciplinare si discosta dagli altri (la prova cieca del novembre 2026 ha mostrato che le
clausole più spesso censurate sono prassi diffusa): confronta ogni clausola della sezione «requisiti di ordine
speciale» con la norma. Regole:

R1  servizi analoghi richiesti su una finestra più corta dei dieci anni (art. 100, c. 11, testo dal 31/12/2024);
R2  fatturato globale su una finestra diversa dai «migliori tre degli ultimi cinque» anni (stessa norma);
R3  fatturato specifico chiesto su un triennio (per l'art. 100, c. 11 è requisito tecnico-professionale, dieci anni);
R4  certificazioni (ISO, EMAS, OHSAS, SA 8000) come requisito di partecipazione;
R5  sede, cantiere, deposito, mezzi o attrezzature da possedere già in gara, senza formula d'impegno;
R6  vincolo territoriale (distanza in km, territorio comunale o provinciale) come requisito.

R1–R3 valgono per i bandi dal 31/12/2024; per i precedenti il rilievo diventa una nota «testo previgente».
Tutti i rilievi sono «da verificare»: ANAC (delibere 284/2025, 345/2025, 408/2025; parere 593/2024) e una parte dei
TAR leggono diversamente la tassatività dei requisiti (art. 100, c. 12). Il rilievo dice quale posizione ANAC tocca.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from ..modello import Citazione, Rilievo
from ._testo import esatto
from .digitale import data_documento

_KB = json.loads((Path(__file__).parent.parent / "dati" / "requisiti_anac.json").read_text(encoding="utf-8"))
CORRETTIVO = date.fromisoformat(_KB["correttivo_in_vigore"])

_INIZIO = re.compile(r"REQUISITI\s+(DI\s+ORDINE\s+SPECIAL[EI]|D[’']ORDINE\s+SPECIAL[EI]|SPECIALI|DI\s+AMMISSIONE)", re.I)
_INIZIO2 = re.compile(r"REQUISITI\s+DI\s+CAPACIT", re.I)
_FINE = re.compile(r"^\s*(?:[0-9]{1,2}(?:\.[0-9]{1,2})*|[A-Z])\s*[.)]?\s*[–-]?\s*(AVVALIMENTO|SUBAPPALTO|GARANZI|SOPRALLUOGO)",
                   re.I)
_INDICE = re.compile(r"\.{4,}|…{2,}")


def blocco_requisiti(testo: str) -> tuple[int, int] | None:
    """Inizio e fine della sezione «requisiti di ordine speciale» nel corpo (non nell'indice)."""
    righe = testo.splitlines(keepends=True)
    offs, o = [], 0
    for r in righe:
        offs.append(o)
        o += len(r)

    def titolo(r):
        t = r.strip()
        return t and len(t) < 160 and not _INDICE.search(t) and sum(c.isupper() for c in t if c.isalpha()) >= \
            0.6 * max(1, sum(c.isalpha() for c in t[:60]))

    for rx in (_INIZIO, _INIZIO2):
        blocchi = []
        for i, r in enumerate(righe):
            if rx.search(r) and not _INDICE.search(r) and not re.search(r"INDICAZIONI|RAGGRUPPAMENTI|CONSORZI", r, re.I) \
                    and (titolo(r) or re.match(r"^\s*[0-9]", r)):
                j = next((k for k in range(i + 1, len(righe)) if _FINE.match(righe[k]) and not _INDICE.search(righe[k])),
                         None)
                if j is not None and j - i > 5:
                    blocchi.append((offs[j] - offs[i], offs[i], offs[j]))
        if blocchi:                       # l'indice senza puntini dà blocchi brevi: vince il più lungo
            _, a, b = max(blocchi)
            return a, b
    return None


def clausole(testo: str, a: int, b: int) -> list[tuple[int, int]]:
    """Clausole del blocco: punti a), b), 1., frasi lunghe. Restituisce intervalli nel testo originale."""
    out, s = [], a
    sep = re.compile(r"(?:(?<=[.;:])\s*\n\s*(?=(?:[a-z]\)|[a-z]\.\s|\d{1,2}[.)]\s|[-•▪]\s|[A-Z])))|\n\s*\n|"
                     r"\n(?=\s*\d{1,2}\.\d{1,2}\.?\s+[A-Z])")
    for m in sep.finditer(testo, a, b):
        if m.start() - s > 30:
            out.append((s, m.start()))
        s = m.end()
    if b - s > 30:
        out.append((s, b))
    return out


def _piano(t: str) -> str:
    t = re.sub(r"-\s*\n\s*", "", t)
    return re.sub(r"\s+", " ", t).strip().lower()


_FIN_BREVE = re.compile(r"ultim[oi]\s+(tre|3|cinque|5|due|2)\s+(anni|esercizi)|ultimo\s+triennio|nel\s+triennio|"
                        r"triennio\s+(antecedente|precedente|anteriore)|esercizi\s+relativi\s+agli\s+anni|"
                        r"\b20\d\d\s*[-/,e]\s*20\d\d\s*[-/,e]\s*20\d\d\b")
_DIECI = re.compile(r"dieci\s+anni|ultimi\s+10\s+anni|decennio")
_MIGLIORI = re.compile(r"migliori\s+(tre|3)")
_ESCLUDI_R1 = re.compile(r"poteri autoritativi|dipendenti|pantouflage|cessat|incompatib|condann|risoluzion|"
                         r"gravi illeciti|annotazion|falso|cause di esclusione|categoria e classe|albo nazionale|comprova|sono provat\w*")
_SERVIZI = re.compile(r"\b(servizi\w*|servizio|contratt\w*|esperienz\w*|eseguit\w*|svolt\w*|prestat\w*|gestit\w*)\b")
_CERT = re.compile(r"\biso\s*(9001|14001|45001|37001|27001)|\buni\s+en\s+iso|\bemas\b|\bohsas|\bsa\s*8000|"
                   r"certificazion\w*\s+(di\s+qualit|del\s+sistema|ambientale)|certificat\w*\s+di\s+qualit")
_OBBLIGO = re.compile(r"possesso|possedere|essere in possesso|dispo\w+|a pena di esclusione|requisit\w*|deve|devono|dovr")
_NON_REQUISITO_CERT = re.compile(r"riduzion\w*|ridott\w*|garanzi|punteggi|premial|criteri\w* di valutazione|"
                                 r"art(icolo|\.)?\s*106")
_BENI = re.compile(r"\b(cantiere|deposito|sede\s+operativa|centro\s+(servizi|di\s+raccolta)|rimessa|autoparco|"
                   r"automezzi|mezzi|attrezzature)\b")
_HAVERE = re.compile(r"\b(disponibilit\w*|disporre|possesso|possedere|avere|essere\s+titolar\w*)\b")
_IMPEGNO = re.compile(r"impegn\w*|in caso di aggiudicazion|ad aggiudicazione|dall?['’]aggiudicazion|alla stipula|"
                      r"prima dell['’]avvio|all['’]avvio|entro\s+\d+\s+giorni|in fase di esecuzione|per l['’]esecuzione|"
                      r"per tutta la durata|nel corso dell['’]appalto|offert\w+ in sede di gara")
_TERRIT = re.compile(r"\b\d+\s*(km|chilometri)\b|raggio\s+di|nel\s+territorio\s+(del|della|dei)\s+(comune|provincia|regione)|"
                     r"ubicat\w+\s+(nel|nella|entro)")


def _regole(c: str, recente: bool):
    """Elenco di (regola, rif. ANAC) per una clausola già normalizzata."""
    out = []
    breve = bool(_FIN_BREVE.search(c)) and not _DIECI.search(c)
    if "fatturato" in c:
        if "fatturato specifico" in c and breve:
            out.append("R3")
        elif "fatturato globale" in c and breve and not _MIGLIORI.search(c):
            out.append("R2")
    elif breve and _SERVIZI.search(c) and not _ESCLUDI_R1.search(c):
        out.append("R1")
    if _CERT.search(c) and _OBBLIGO.search(c) and not _NON_REQUISITO_CERT.search(c) \
            and not re.search(r"deve essere posseduto (dal|da|almeno)", c):
        out.append("R4")
    cb = re.sub(r"mezzi di prova|fanno valere i mezzi[^.;]*", "", c)
    if re.search(r"art(icolo|\.)?\s*6[57]\b|consorzi", cb):
        cb = ""
    if _BENI.search(cb) and _HAVERE.search(cb) and not _IMPEGNO.search(c) and not "fatturato" in c:
        out.append("R5")
    if _TERRIT.search(c):                 # anche come impegno resta una condizione di partecipazione (ANAC 284/2025)
        out.append("R6")
    return [r for r in out if recente or r not in ("R1", "R2", "R3")], [r for r in out if not recente and r in ("R1", "R2", "R3")]


def analizza_testo(k: str, testo: str, quando: date | None = None) -> dict:
    """Per un disciplinare: blocco trovato, data, clausole segnalate per regola (usato anche dal banco di prova)."""
    quando = quando or date.today()
    recente = quando >= CORRETTIVO
    blocco = blocco_requisiti(testo)
    trovate, previgenti = [], []
    if blocco:
        for a, b in clausole(testo, *blocco):
            c = _piano(testo[a:b])
            if len(c.split()) < 6:
                continue
            reg, prev = _regole(c, recente)
            if reg:
                trovate.append({"regole": reg, "a": a, "b": b, "testo": c[:300]})
            if prev:
                previgenti.append({"regole": prev, "a": a, "b": b, "testo": c[:300]})
    return {"doc": k, "data": quando.isoformat(), "testo_vigente": "correttivo" if recente else "previgente",
            "blocco": blocco, "trovate": trovate, "previgenti": previgenti}


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    out: list[Rilievo] = []
    for k, d in docs.items():
        testo = "\n".join(d.pagine)
        confini, o = [], 0
        for p_ in d.pagine:
            o += len(p_) + 1
            confini.append(o)
        if not re.search(r"requisiti\s+di\s+(ordine\s+speciale|capacit)", testo, re.I):
            continue                       # non è un disciplinare di gara
        quando = data_documento(d) or date.today()
        ris = analizza_testo(k, testo, quando)
        if not ris["blocco"]:
            fonti and fonti.registra("requisiti", k, "sezione dei requisiti speciali non individuata", "non trovato", k)
            continue
        visti = set()
        for x in ris["trovate"]:
            for r in x["regole"]:
                if (r, x["a"]) in visti:
                    continue
                visti.add((r, x["a"]))
                v = _KB["regole"][r]
                # la citazione resta dentro una pagina: il verificatore cerca pagina per pagina
                fine_pag = next((o for o in confini if o > x["a"]), len(testo))
                grezzo = testo[x["a"]:min(x["b"], x["a"] + 400, fine_pag - 1)]
                grezzo = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", grezzo)   # come normalizza(): parole spezzate a capo
                cit = re.sub(r"\s+", " ", grezzo).strip()
                out.append(Rilievo(
                    id=f"RQ{len(out) + 1}", tipo="clausola", gravita=v["gravita"], certezza="da verificare",
                    titolo=f"{k}: {v['titolo']}",
                    spiegazione=f"{v['norma']} Posizione ANAC: {v['anac']} {v.get('contrasto', '')}".strip(),
                    citazioni=[Citazione(k, cit)], origine="rilevatore:requisiti"))
        for x in ris["previgenti"]:
            fonti and fonti.registra("requisiti", k, f"{', '.join(x['regole'])}: bando anteriore al 31/12/2024", "conforme", k,
                                     dettaglio="testo previgente dell'art. 100, c. 11: finestra triennale ammessa")
    return out
