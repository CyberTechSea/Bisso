"""Rilevatori deterministici: propongono rilievi senza modello linguistico.

Ogni rilevatore restituisce rilievi con citazioni prese alla lettera dal testo; poi passano dal verificatore
come tutti gli altri. Quelli che interrogano fonti esterne allegano la risposta (con data) come prova esterna
e registrano ogni controllo, anche quelli andati a buon fine, nel registro delle consultazioni.
"""
from __future__ import annotations

from .aritmetica import rileva as aritmetica
from .bibliografia import rileva as bibliografia
from .citazioni import rileva as citazioni
from .codice import rileva as codice
from .confronti import rileva as confronti
from .coordinate import rileva as coordinate
from .digitale import rileva as digitale
from .identificativi import rileva as identificativi
from .importi import rileva as importi
from .nomi import rileva as nomi
from .norme import rileva as norme
from .requisiti import rileva as requisiti
from .rinvii import rileva as rinvii
from .ripartizioni import rileva as ripartizioni
from .samuelson import rileva as samuelson
from .specie import rileva as specie
from .statistiche import rileva as statistiche
from .termini import rileva as termini
from .versioni import rileva as versioni

REGISTRO = {"aritmetica": aritmetica, "rinvii": rinvii, "statistiche": statistiche, "importi": importi, "bibliografia": bibliografia,
            "norme": norme, "specie": specie, "coordinate": coordinate, "termini": termini, "samuelson": samuelson,
            "citazioni": citazioni, "codice": codice, "identificativi": identificativi, "versioni": versioni, "confronti": confronti, "ripartizioni": ripartizioni, "nomi": nomi,
            "digitale": digitale, "requisiti": requisiti}

# descrizioni per l'interfaccia: (etichetta, usa fonti esterne)
DESCRIZIONI = {
    "aritmetica": ("Conti delle tabelle: quantità × prezzo, subtotali, totali, righe di scenario", False),
    "rinvii": ("Tabelle, figure e allegati citati ma assenti", False),
    "statistiche": ("Valori p ricalcolati, test GRIM", False),
    "samuelson": ("Massimi e minimi impossibili per media, DS e n", False),
    "importi": ("Stessa voce con importi diversi", False),
    "coordinate": ("Coordinate: punti anomali, UTM, superfici, differenze tra documenti", False),
    "termini": ("Termini e date di firma incoerenti", False),
    "identificativi": ("CUP e CIG malformati o diversi", False),
    "citazioni": ("Citazioni autore-anno contro bibliografia; DOI su Crossref", True),
    "bibliografia": ("Ritrattazioni e correzioni dei DOI (Crossref)", True),
    "norme": ("Riferimenti normativi su EUR-Lex (Cellar) e Normattiva", True),
    "specie": ("Nomi scientifici su WoRMS", True),
    "versioni": ("Registro delle modifiche tra versioni", False),
    "confronti": ("Motore di confronto: stessa voce con valori diversi tra documenti (importi, date, durate, quantità, "
                  "conteggi, versioni, parametri), in italiano e in inglese", False),
    "nomi": ("Nomi propri scritti in modi diversi nel fascicolo (ditte, enti, persone)", False),
    "ripartizioni": ("Quote oltre il 100%, parti che superano il tutto, percentuali applicate male, tabelle dei "
                     "punteggi che non sommano al massimo dichiarato", False),
    "digitale": ("Digitale, cyber e IA (RTD, CISO, referente IA): determinazioni ACN e AgID superate, Piano triennale, "
                 "scadenze di accessibilità, termini di notifica degli incidenti", False),
    "requisiti": ("Requisiti di partecipazione nei disciplinari contro l'art. 100 d.lgs. 36/2023 e le posizioni ANAC: "
                  "finestre di tre anni, certificazioni, cantieri e mezzi già in gara, vincoli territoriali", False),
    "codice": ("Testo contro codice: parametri, versioni delle dipendenze, file e funzioni citati", False),
}


def esegui(nomi, docs, caso=None, fonti=None):
    """Esegue i rilevatori. caso.parametri["ambito"] = {rilevatore: [ruoli]} limita un rilevatore ad alcuni ruoli
    (es. le citazioni bibliografiche solo sulla relazione e le sue versioni, non sulla corrispondenza)."""
    out = []
    ambito = ((caso.parametri or {}).get("ambito", {}) if caso is not None else {})
    for n in nomi:
        if n not in REGISTRO:
            raise ValueError(f"rilevatore sconosciuto: {n} (disponibili: {', '.join(REGISTRO)})")
        sel = docs
        if n in ambito and caso is not None:
            sel = {k: d for k, d in docs.items() if caso.ruolo(k) in ambito[n]}
        out.extend(REGISTRO[n](sel, caso=caso, fonti=fonti) or [])
    return out
