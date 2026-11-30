"""Controprova: il risultato si rimette a confronto con i documenti originali, per una seconda strada.

La prima verifica legge ogni documento con un estrattore (pdftotext, lettore XML dei DOCX, OCR) e cerca lì
le citazioni. La controprova riparte dai file originali e:

1. ricalcola l'impronta sha256 di ogni file e la confronta con quella registrata all'analisi
   (il documento non è cambiato nel frattempo);
2. riestrae il testo con un estrattore indipendente (pypdf al posto di pdftotext e viceversa, python-docx al
   posto del lettore XML; i file di testo e di codice si rileggono byte per byte);
3. ricerca ogni citazione dei rilievi verificati e ricontrolla ogni assenza confermata nel nuovo testo.

Una prova ritrovata da entrambe le strade è robusta. Una prova che la seconda strada non ritrova è fragile:
dipende da come il primo estrattore ha letto il file (colonne, tabelle, sillabazione, OCR) e va guardata
sull'originale. È la stessa logica della doppia lettura indipendente nella revisione dei dati.
"""
from __future__ import annotations

import hashlib
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from . import trace
from .confronto import confronta, normalizza
from .ingest import _codice, linguaggio


@dataclass
class EsitoControprova:
    impronte: dict = field(default_factory=dict)      # doc -> {"analisi", "ora", "uguale"}
    estrattori: dict = field(default_factory=dict)    # doc -> (primo, secondo)
    prove: list = field(default_factory=list)         # una voce per citazione o assenza
    per_rilievo: dict = field(default_factory=dict)   # id -> robusta | fragile | non ricontrollabile

    def riepilogo(self) -> dict:
        c = [p for p in self.prove if p["genere"] == "citazione"]
        a = [p for p in self.prove if p["genere"] == "assenza"]
        return {"citazioni": len(c), "confermate": sum(p["esito"] == "confermata" for p in c),
                "con_tolleranza": sum(p["esito"] == "confermata con tolleranza" for p in c),
                "non_ritrovate": sum(p["esito"] == "non ritrovata" for p in c),
                "non_ricontrollabili": sum(p["esito"] == "non ricontrollabile" for p in self.prove),
                "assenze": len(a), "assenze_confermate": sum(p["esito"] == "confermata" for p in a),
                "file_cambiati": [k for k, v in self.impronte.items() if not v["uguale"]],
                "rilievi_fragili": sorted(k for k, v in self.per_rilievo.items() if v == "fragile")}


def _seconda_lettura(p: Path) -> tuple[str, list[str]]:
    """(nome dell'estrattore, pagine) con una strada diversa da quella dell'analisi."""
    suf = p.suffix.lower()
    if suf == ".pdf":
        if shutil.which("pdftotext"):                 # la prima lettura ha usato pdftotext -layout
            try:
                from pypdf import PdfReader
                return "pypdf", [pg.extract_text() or "" for pg in PdfReader(str(p)).pages]
            except Exception:
                out = subprocess.run(["pdftotext", "-enc", "UTF-8", "-raw", str(p), "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
                return "pdftotext -raw", out.split("\f")
        # pdftotext manca: la prima lettura ha usato pypdf. Serve un'altra strada.
        try:                                           # pdfminer.six: libreria diversa, indipendente
            from pdfminer.high_level import extract_text
            return "pdfminer", extract_text(str(p)).split("\f")
        except ImportError:
            pass
        from pypdf import PdfReader                    # ripiego: stessa libreria, altra modalità
        return ("pypdf layout (pdftotext non installato: controprova parziale)",
                [pg.extract_text(extraction_mode="layout") or "" for pg in PdfReader(str(p)).pages])
    if suf == ".docx":
        import docx
        d = docx.Document(str(p))
        righe = [par.text for par in d.paragraphs]
        for t in d.tables:
            for r in t.rows:
                righe.append("  ".join(c.text for c in r.cells))
        return "python-docx", ["\n".join(righe)]
    if linguaggio(p):
        return "rilettura del sorgente", _codice(p)
    from .ingest import leggi_testo
    return "rilettura del testo", leggi_testo(p).split("\f")


def _spiega(e: Exception) -> str:
    """Un messaggio che dica cosa manca davvero (non «FileNotFoundError», che fa pensare a un documento)."""
    if isinstance(e, FileNotFoundError) and getattr(e, "filename", None) in ("pdftotext", "pdftoppm", "tesseract"):
        return f"estrattore alternativo non disponibile: {e.filename} non installato (macOS: brew install poppler)"
    if isinstance(e, ImportError):
        return f"estrattore alternativo non disponibile: modulo {getattr(e, 'name', '') or e} mancante"
    return f"seconda lettura fallita: {type(e).__name__}: {str(e)[:120]}"


def esegui(ris) -> EsitoControprova:
    es = EsitoControprova()
    seconde: dict[str, list[tuple[str, str]]] = {}
    for k, d in ris.docs.items():
        ora = hashlib.sha256(d.percorso.read_bytes()).hexdigest()
        prima = getattr(d, "sha256", None) or ora
        es.impronte[k] = {"analisi": prima, "ora": ora, "uguale": prima == ora}
        try:
            nome, pagine = _seconda_lettura(d.percorso)
        except Exception as e:                        # la controprova non deve mai far cadere l'analisi
            nome, pagine = _spiega(e), []
        es.estrattori[k] = ("analisi", nome)
        seconde[k] = [(normalizza(pg), pg) for pg in pagine if pg.strip()]
        trace.evento("controprova_doc", doc=k, estrattore=nome, pagine=len(seconde[k]), impronta_uguale=prima == ora)

    for r in ris.rilievi:
        if not r.verificato:
            continue
        stati = []
        for c in r.citazioni:
            if not c.trovata:
                continue
            pag = seconde.get(c.doc) or []
            if not pag:
                esito, punt = "non ricontrollabile", None
            else:
                migliore = 0.0
                esito = "non ritrovata"
                for pn, po in pag:
                    e, ok, _ = confronta(c.testo, pn, po, "normalizzato", None, True)
                    if ok:
                        esito, migliore = "confermata", 1.0
                        break
                    e2, ok2, _ = confronta(c.testo, pn, po, "tollerante", 0.9, True)
                    if ok2 and e2.punteggio > migliore:
                        esito, migliore = "confermata con tolleranza", e2.punteggio
                punt = round(migliore, 3)
            es.prove.append({"rilievo": r.id, "genere": "citazione", "doc": c.doc, "testo": c.testo[:160],
                             "esito": esito, "punteggio": punt})
            trace.evento("controprova", rif=r.id, genere="citazione", doc=c.doc, testo=c.testo[:120], esito=esito,
                         punteggio=punt)
            stati.append(esito)
        for a in r.assenze:
            if not a.confermata:
                continue
            pag = seconde.get(a.doc) or []
            if not pag:
                esito = "non ricontrollabile"
            else:
                t = normalizza(a.termine)
                esito = "confermata" if not any(t in pn for pn, _ in pag) else "smentita"
            es.prove.append({"rilievo": r.id, "genere": "assenza", "doc": a.doc, "testo": a.termine, "esito": esito,
                             "punteggio": None})
            trace.evento("controprova", rif=r.id, genere="assenza", doc=a.doc, testo=a.termine, esito=esito)
            stati.append(esito)
        if not stati:
            continue
        cambiati = any(not es.impronte.get(c.doc, {}).get("uguale", True) for c in r.citazioni)
        if cambiati or any(s in ("non ritrovata", "smentita") for s in stati):
            es.per_rilievo[r.id] = "fragile"
        elif all(s == "non ricontrollabile" for s in stati):
            es.per_rilievo[r.id] = "non ricontrollabile"
        else:
            es.per_rilievo[r.id] = "robusta"
    trace.evento("controprova_fine", **es.riepilogo())
    return es
