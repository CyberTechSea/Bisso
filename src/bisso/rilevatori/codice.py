"""Testo contro codice: quello che un manoscritto, una relazione o un capitolato dichiara del software
corrisponde a quello che il codice fa davvero?

1. Parametri: valori dichiarati nel testo («soglia di 0,05», «learning rate 0.001», «seed 42», «1000 iterazioni»)
   contro le assegnazioni nel codice (alpha = 0.05, learning_rate=1e-3, random_state=42, n_iter: 1000).
2. Dipendenze: versioni citate nel testo («scikit-learn 1.3») contro i file dei requisiti (requirements.txt,
   pyproject, environment.yml, package.json, DESCRIPTION).
3. Riferimenti: file e funzioni nominati nel testo («script analisi.py», «la funzione stima_densita()») che
   non esistono in nessun file di codice del fascicolo.

Il nome del parametro nel testo si riconosce dal nome nel codice (learning_rate ↔ «learning rate») e da un
piccolo dizionario italiano-inglese (soglia ↔ threshold, seme ↔ seed, iterazioni ↔ iterations…).
"""
from __future__ import annotations

import re

from ..ingest import linguaggio
from ..modello import Citazione, Rilievo

_ASSEGNA = re.compile(r"(?:^|[\s,(;{])(?:const\s+|let\s+|var\s+|final\s+|static\s+|private\s+|public\s+|double\s+|int\s+|float\s+)*"
                      r"([A-Za-z_][A-Za-z0-9_]{1,40})\s*(?::\s*[A-Za-z_\[\]]+\s*)?(?:=|<-|:=|:)\s*"
                      r"(-?\d+(?:\.\d+)?(?:[eE]-?\d+)?)(?![\w.])")
_REQ = re.compile(r"^\s*[\"']?([A-Za-z0-9_.\-]+)\s*(?:\[[^\]]*\])?\s*(==|>=|<=|~=|=|\^|@)\s*v?(\d+(?:\.\d+){0,2})", re.M)
_REQ_JSON = re.compile(r"\"([A-Za-z0-9_.@/\-]+)\"\s*:\s*\"[\^~>=]*(\d+(?:\.\d+){0,2})\"")
_FILE = re.compile(r"\b([\w\-]+\.(?:py|R|r|ipynb|js|ts|m|jl|java|cpp|c|sh|sql|go|rs|rb))\b")
_FUNZ = re.compile(r"(?:funzione|function|metodo|method|routine)\s+[`«\"]?([A-Za-z_][A-Za-z0-9_]{2,})\(\)?", re.I)
_NUM = r"(-?\d+(?:[.,]\d+)?(?:\s*[×x]\s*10\s*\^?\s*-?\d+|[eE]-?\d+)?)"

SINONIMI = {
    "threshold": ["soglia"], "alpha": ["alfa", "livello di significatività", "significatività"],
    "seed": ["seme", "seed"], "random_state": ["seme", "seed", "random state"],
    "iterations": ["iterazioni"], "n_iter": ["iterazioni"], "max_iter": ["iterazioni"], "niter": ["iterazioni"],
    "epochs": ["epoche"], "n_epochs": ["epoche"], "learning_rate": ["tasso di apprendimento", "learning rate"],
    "lr": ["tasso di apprendimento", "learning rate"], "batch_size": ["dimensione del batch", "batch size", "batch"],
    "n_estimators": ["alberi", "stimatori", "trees", "estimators"], "bootstrap": ["bootstrap", "repliche bootstrap"],
    "n_boot": ["bootstrap", "repliche bootstrap"], "nperm": ["permutazioni"], "n_permutations": ["permutazioni"],
    "k": ["k"], "n_clusters": ["cluster", "gruppi"], "window": ["finestra"], "dropout": ["dropout"],
    "test_size": ["test", "quota di test"], "folds": ["fold", "pieghe"], "n_splits": ["fold", "pieghe"],
    "tolerance": ["tolleranza"], "tol": ["tolleranza"], "confidence": ["confidenza"], "ci": ["intervallo di confidenza"],
}


def _num(x: str) -> float | None:
    x = x.replace(" ", "").replace(",", ".")
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)(?:[×x]10\^?(-?\d+))?", x)
    if m:
        return float(m.group(1)) * (10 ** int(m.group(2)) if m.group(2) else 1)
    try:
        return float(x)
    except ValueError:
        return None


def _etichette(nome: str) -> list[str]:
    parti = re.sub(r"([a-z])([A-Z])", r"\1 \2", nome).replace("_", " ").lower().strip()
    out = {nome.lower(), parti}
    for k, v in SINONIMI.items():
        if nome.lower() == k or nome.lower().endswith("_" + k):
            out.update(v)
    return sorted((e for e in out if len(e) >= 2), key=len, reverse=True)


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    codice = {k: d for k, d in docs.items() if linguaggio(d.percorso)}
    testi = {k: d for k, d in docs.items() if k not in codice}
    if not codice or not testi:
        return []
    out: list[Rilievo] = []

    def registra(cosa, esito, stato, doc):
        if fonti is not None:
            fonti.registra("codice", cosa, esito, stato, doc)

    # ------------------------------------------------------------ 1. parametri
    param: dict[str, list] = {}
    for k, d in codice.items():
        for p in d.pagine:
            for riga in p.splitlines():
                if riga.lstrip().startswith(("#", "//", "%", "--", ";")) and "=" not in riga:
                    continue
                for m in _ASSEGNA.finditer(riga):
                    v = _num(m.group(2))
                    if v is not None and m.group(1).lower() not in ("i", "j", "x", "y", "n", "return", "range"):
                        param.setdefault(m.group(1), []).append((k, v, riga.strip()))
    visti = set()
    for nome, occ in param.items():
        valori = {v for _, v, _ in occ}
        # nomi come «count», «unit», «if» sono parole comuni: un testo che li usa non sta parlando di quella variabile.
        # Si confrontano solo identificatori riconoscibili (con _ o cifre o maiuscole interne) e i parametri noti.
        riconoscibile = ("_" in nome or re.search(r"\d", nome) or re.search(r"[a-z][A-Z]", nome)
                         or nome.lower() in SINONIMI)
        if not riconoscibile or len({k for k, _, _ in occ}) > 3:
            continue
        for et in _etichette(nome):
            rx = re.compile(r"\b" + re.escape(et).replace(r"\ ", r"[\s_]+") + r"\b[^.\n;]{0,35}?(?:=|pari a|di|of|:|a)?\s*" + _NUM, re.I)
            for kt, d in testi.items():
                for p in d.pagine:
                    for m in rx.finditer(p):
                        v = _num(m.group(1))
                        if v is None or (kt, nome, v) in visti:
                            continue
                        visti.add((kt, nome, v))
                        cit_t = Citazione(kt, re.sub(r"\s+", " ", m.group(0)).strip())
                        if any(abs(v - w) <= 1e-9 * max(1, abs(w)) for w in valori):
                            registra(f"{nome} = {v:g}", f"testo ({kt}) e codice concordano", "conforme", kt)
                        else:
                            kc, w, riga = occ[0]
                            registra(f"{nome}", f"testo {v:g}, codice {', '.join(f'{x:g}' for x in sorted(valori))}",
                                     "difforme", kt)
                            out.append(Rilievo(
                                id=f"CD{len(out) + 1}", tipo="contraddizione", gravita="alta" if len(valori) == 1 else "media",
                                certezza="da verificare",
                                titolo=f"{kt} dichiara {et} = {m.group(1)}, il codice ({kc}) usa {nome} = {w:g}",
                                spiegazione="Il valore scritto nel testo non coincide con quello assegnato nel codice"
                                            + (f" (nel codice compaiono più valori: {', '.join(f'{x:g}' for x in sorted(valori))})"
                                               if len(valori) > 1 else "") + ". Verificare quale versione ha prodotto i risultati.",
                                citazioni=[cit_t, Citazione(kc, riga)], origine="rilevatore:codice"))
                break
    # ------------------------------------------------------------ 2. dipendenze
    vers: dict[str, tuple] = {}
    for k, d in codice.items():
        t = d.testo
        for m in list(_REQ.finditer(t)) + list(_REQ_JSON.finditer(t)):
            nome, ver = (m.group(1), m.group(3)) if m.re is _REQ else (m.group(1), m.group(2))
            if len(nome) >= 2 and not nome.isdigit():
                vers.setdefault(nome.lower(), (k, ver, re.sub(r"\s+", " ", m.group(0)).strip()))
    for nome, (kc, ver, riga) in vers.items():
        rx = re.compile(r"\b" + re.escape(nome) + r"\b[\s(]*(?:v(?:ersion[e]?)?\.?\s*)?(\d+\.\d+(?:\.\d+)?)", re.I)
        for kt, d in testi.items():
            m = rx.search(d.testo)
            if not m:
                continue
            a, b = m.group(1).split(".")[:2], ver.split(".")[:2]
            ok = a == b[:len(a)] or a[:len(b)] == b
            registra(f"{nome} {m.group(1)}", f"requisiti: {ver}", "conforme" if ok else "difforme", kt)
            if not ok:
                out.append(Rilievo(
                    id=f"CD{len(out) + 1}", tipo="terminologica", gravita="media", certezza="da verificare",
                    titolo=f"{kt} cita {nome} {m.group(1)}, i requisiti ({kc}) fissano {ver}",
                    spiegazione="La versione dichiarata nel testo non è quella dei requisiti del codice: i risultati "
                                "potrebbero non essere riproducibili con l'ambiente indicato.",
                    citazioni=[Citazione(kt, re.sub(r"\s+", " ", m.group(0)).strip()), Citazione(kc, riga)],
                    origine="rilevatore:codice"))
    # ------------------------------------------------------------ 3. file e funzioni nominati
    nomi_file = {d.percorso.name.lower() for d in codice.values()}
    tutto_codice = "\n".join(d.testo for d in codice.values())
    mancanti_per_testo: dict[str, list] = {}
    for kt, d in testi.items():
        gia = set()
        for m in _FILE.finditer(d.testo):
            nome = m.group(1)
            prima = d.testo[max(0, m.start() - 120):m.start()]
            if re.search(r"(?:https?://|www\.|%)\S*$", prima) or nome.lower() in gia:
                continue                # parte di un indirizzo web (pixi.sh, …%2Fnotebook.ipynb), o già segnalato
            if nome[0].isupper() and nome.rsplit(".", 1)[1] in ("jl", "js"):
                continue                # nomi di pacchetti: Drifters.jl, Node.js
            gia.add(nome.lower())
            if m.group(1).lower() not in nomi_file and m.group(1).lower() not in tutto_codice.lower():
                mancanti_per_testo.setdefault(kt, []).append(m.group(1))
                if len(mancanti_per_testo[kt]) > 5:
                    continue                # oltre cinque: è un elenco di file di un altro progetto, si riassume sotto
                out.append(Rilievo(
                    id=f"CD{len(out) + 1}", tipo="rinvio", gravita="bassa", certezza="da verificare",
                    titolo=f"{kt} nomina il file {m.group(1)}, assente dal codice caricato",
                    spiegazione="Il file non è tra quelli caricati e nessun file di codice lo richiama.",
                    citazioni=[Citazione(kt, m.group(1))], origine="rilevatore:codice"))
        for m in _FUNZ.finditer(d.testo):
            f = m.group(1)
            if not re.search(rf"(?:def|function|func|fn|sub|void|<-|=)\s*{re.escape(f)}\b|\b{re.escape(f)}\s*(?:<-|=)\s*function",
                             tutto_codice):
                out.append(Rilievo(
                    id=f"CD{len(out) + 1}", tipo="rinvio", gravita="bassa", certezza="da verificare",
                    titolo=f"{kt} cita la funzione {f}, non definita nel codice caricato",
                    spiegazione="Nessun file di codice definisce una funzione con questo nome.",
                    citazioni=[Citazione(kt, re.sub(r"\s+", " ", m.group(0)).strip())], origine="rilevatore:codice"))
    for kt, nomi in mancanti_per_testo.items():
        if len(nomi) > 5:
            out.append(Rilievo(
                id=f"CD{len(out) + 1}", tipo="rinvio", gravita="bassa", certezza="da verificare",
                titolo=f"{kt} nomina altri {len(nomi) - 5} file assenti dal codice caricato",
                spiegazione="Oltre ai cinque già segnalati, il documento nomina " + ", ".join(nomi[5:25])
                            + ("…" if len(nomi) > 25 else "") + ": probabilmente parti del progetto non caricate.",
                citazioni=[Citazione(kt, nomi[5])], origine="rilevatore:codice"))
    return out
