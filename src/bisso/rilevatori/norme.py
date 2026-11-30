"""Riferimenti normativi: estrazione, risoluzione su fonti ufficiali, controlli di esistenza, vigenza e soglie.

Atti UE: Cellar (Ufficio delle pubblicazioni) via SPARQL, una sola interrogazione per tutti i CELEX citati.
Un CELEX assente dalla risposta non esiste: il rilievo nasce dalla fonte, non da un'opinione. Per un numero
inesistente si cercano gli atti con la stessa data citata nel testo: spesso il refuso si corregge da solo.
Norme italiane: conoscenza di base dichiarata (dati/norme_it.json) e articoli registrati da Normattiva.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from ..modello import Citazione, ProvaEsterna, Rilievo
from ._testo import date_in, esatto, frase, numero

_KB = json.loads((Path(__file__).parent.parent / "dati" / "norme_it.json").read_text(encoding="utf-8"))
_CONF = {k: v for k, v in _KB.get("_confusioni", {}).items() if not k.startswith("_")}
_RUOLI = {"ciso": "CISO / referente cybersicurezza", "rtd": "RTD", "ia": "referente IA"}


def _etichetta_chiave(c: str) -> str:
    return c.replace("dlgs:", "d.lgs. ").replace("dl:", "d.l. ").replace("legge:", "l. ")


def _data_documento(d) -> date | None:
    """La data più recente scritta nel documento: approssima la data dell'atto."""
    tutte = [x for p in d.pagine for x, *_ in date_in(p) if 1990 <= x.year <= date.today().year + 1]
    return max(tutte) if tutte else None

_UE_VECCHIO = re.compile(r"\b(\d{2}|\d{4})/(\d{1,4})/(CEE|CE|UE|EEC|EC|EU|Euratom)\b")
_UE_NUOVO = re.compile(r"\((UE|EU)\)\s*(?:n\.\s*)?(\d{4})/(\d{1,4})\b")
_TIPO_UE = re.compile(r"(direttiva|directive|regolamento|regulation|decisione|decision)", re.I)
_IT = re.compile(r"\b(d\.\s?lgs\.?|decreto\s+legislativo|d\.\s?l\.|decreto[- ]legge|legge|l\.)\s*(?:n\.?\s*°?\s*)?"
                 r"(\d{1,4})\s*(?:/|del\s+)(\d{4}|\d{2})\b", re.I)
_ART = re.compile(r"art(?:icolo|t?\.)?\s*(\d+)(?:[\s-]?(bis|ter|quater))?(?:,?\s*comm[ai]\s*(\d+))?"
                  r"(?:,?\s*lett(?:era|\.)?\s*([a-z]))?[\s,)]*(?:del(?:l[a'’]\s*)?|d\.)?\s*$", re.I)
_IMPORTO = re.compile(r"(?:€|euro)\s*\.?\s*(\d{1,3}(?:\.\d{3})+(?:,\d{2})?|\d+(?:,\d{2})?)", re.I)
_CODICE = {"d.lgs": "dlgs", "decreto legislativo": "dlgs", "d.l": "dl", "decreto legge": "dl", "decreto-legge": "dl",
           "legge": "legge", "l": "legge"}


def _tipo_it(s: str) -> str:
    s = re.sub(r"\s+", " ", s.lower()).replace(". ", ".").rstrip(".")
    return _CODICE.get(s, _CODICE.get(s.replace(" ", ""), "legge"))


def _anno(a: str) -> int:
    a = int(a)
    return a if a > 100 else (1900 + a if a >= 50 else 2000 + a)


def estrai(docs) -> list[dict]:
    out = []
    for k, d in docs.items():
        for ip, p in enumerate(d.pagine, 1):
            for m in _UE_VECCHIO.finditer(p):
                anno, num = _anno(m.group(1)), int(m.group(2))
                prima = p[max(0, m.start() - 60):m.start()]
                t = _TIPO_UE.findall(prima)
                tipo = {"direttiva": "L", "directive": "L", "regolamento": "R", "regulation": "R"}.get(
                    (t[-1] if t else "direttiva").lower(), "D")
                out.append({"doc": k, "pagina": ip, "ambito": "UE", "celex": f"3{anno}{tipo}{num:04d}",
                            "testo": m.group(0), "a": m.start(), "b": m.end(), "p": p})
            for m in _UE_NUOVO.finditer(p):
                anno, num = int(m.group(2)), int(m.group(3))
                t = _TIPO_UE.findall(p[max(0, m.start() - 40):m.start()])
                tipo = {"regolamento": "R", "regulation": "R", "decisione": "D", "decision": "D"}.get(
                    (t[-1] if t else "direttiva").lower(), "L")
                out.append({"doc": k, "pagina": ip, "ambito": "UE", "celex": f"3{anno}{tipo}{num:04d}",
                            "testo": m.group(0), "a": m.start(), "b": m.end(), "p": p})
            for m in _IT.finditer(p):
                chiave = f"{_tipo_it(m.group(1))}:{int(m.group(2))}/{_anno(m.group(3))}"
                art = _ART.search(re.sub(r"\s+", " ", p[max(0, m.start() - 70):m.start()]))
                out.append({"doc": k, "pagina": ip, "ambito": "IT", "chiave": chiave, "testo": m.group(0),
                            "articolo": art.groups() if art else None, "a": m.start(), "b": m.end(), "p": p})
    return out


def _cita(r: dict, larga=False) -> Citazione:
    p = r["p"]
    if larga:
        s, e = frase(p, r["a"], massimo=180)
        return Citazione(r["doc"], esatto(p, s, e).strip(" .;"))
    return Citazione(r["doc"], esatto(p, max(0, r["a"] - 30), min(len(p), r["b"] + 30)))


def _simili(titolo: str, contesto: str) -> float:
    parole = lambda x: {w for w in re.findall(r"[a-zà-ù]{5,}", x.lower())}
    a, b = parole(titolo), parole(contesto)
    return len(a & b) / max(1, len(a))


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    rif = estrai(docs)
    out: list[Rilievo] = []
    # ---------------------------------------------------------------- UE
    ue = [r for r in rif if r["ambito"] == "UE"]
    if ue and fonti is not None:
        ris = fonti.eurlex_atti([r["celex"] for r in ue])
        visti = set()
        for r in ue:
            if (r["doc"], r["celex"]) in visti:
                continue
            visti.add((r["doc"], r["celex"]))
            rec = ris["voci"].get(r["celex"])
            if rec is None:
                fonti.registra("eurlex", r["celex"], "fonte non raggiunta e atto non in cache", "non consultata", r["doc"])
                continue
            url = f"https://eur-lex.europa.eu/legal-content/IT/ALL/?uri=CELEX:{r['celex']}"
            ris_c, ris_v = rec["consultata"], rec.get("via", "")
            atto = rec["dati"] if rec["presente"] else None
            if atto:
                fonti.registra("eurlex", f"{r['testo']} → {r['celex']}", atto["titolo"],
                               "conforme" if atto["in_vigore"] else "difforme", r["doc"], url, ris_c, ris_v,
                               "in vigore" if atto["in_vigore"] else "non più in vigore")
                if not atto["in_vigore"]:
                    out.append(Rilievo(
                        id=f"NO{len(out) + 1}", tipo="citazionale", gravita="media", certezza="da verificare",
                        titolo=f"{r['doc']}: «{r['testo']}» non è più in vigore",
                        spiegazione=f"Il registro ufficiale indica l'atto {r['celex']} («{atto['titolo']}») come non più in "
                                    "vigore. Se è richiamato come norma applicabile va sostituito con l'atto vigente "
                                    "(per le direttive codificate, la versione codificata).",
                        citazioni=[_cita(r)], origine="rilevatore:norme", fonte="esterna",
                        esterne=[ProvaEsterna("eurlex", r["celex"], "non in vigore", True, url, ris_c, ris_v)]))
                continue
            # non esiste: cerco atti con la stessa data citata nella frase
            s, e = frase(r["p"], r["a"], massimo=260)
            contesto = r["p"][s:e]
            candidati, nota = [], ""
            for d_, *_ in date_in(contesto):
                if d_.year == int(r["celex"][1:5]):
                    alt = fonti.eurlex_stessa_data(d_.isoformat(), r["celex"][:6])
                    candidati = sorted(alt["atti"].items(), key=lambda kv: -_simili(kv[1], contesto))
                    break
            if candidati and _simili(candidati[0][1], contesto) >= 0.5:
                nota = (f" Atti UE della stessa data: il più vicino al contesto è {candidati[0][0]} — "
                        f"«{candidati[0][1]}». Probabile refuso.")
            fonti.registra("eurlex", f"{r['testo']} → {r['celex']}", "il CELEX non esiste nel registro ufficiale", "difforme",
                           r["doc"], url, ris_c, ris_v, nota.strip())
            out.append(Rilievo(
                id=f"NO{len(out) + 1}", tipo="citazionale", gravita="alta",
                titolo=f"{r['doc']}: «{r['testo']}» non esiste nel registro degli atti UE",
                spiegazione=f"Il riferimento corrisponde al CELEX {r['celex']}, assente dal registro ufficiale (Cellar, "
                            f"Ufficio delle pubblicazioni dell'UE).{nota}",
                citazioni=[_cita(r)], origine="rilevatore:norme", fonte="esterna",
                esterne=[ProvaEsterna("eurlex", r["celex"], "CELEX assente dal registro", True, url, ris_c, ris_v)]))
    # ---------------------------------------------------------------- IT
    visti_it = set()
    for r in [x for x in rif if x["ambito"] == "IT"]:
        kb = _KB.get(r["chiave"])
        firma = (r["doc"], r["chiave"], tuple((x or "").lower() for x in (r["articolo"] or ())))
        if firma in visti_it:
            continue
        visti_it.add(firma)
        art = r["articolo"]
        etichetta = _etichetta_chiave(r["chiave"])
        if kb is None and r["chiave"] in _CONF:
            alt = [(c, _KB[c]) for c in _CONF[r["chiave"]] if c in _KB]
            if alt:
                elenco = "; ".join(f"{_etichetta_chiave(c)} («{v['titolo']}»)" for c, v in alt)
                fonti and fonti.registra("norme", etichetta, "nessun atto noto con questi estremi", "difforme", r["doc"],
                                         dettaglio=f"atti vicini: {elenco}")
                out.append(Rilievo(
                    id=f"NO{len(out) + 1}", tipo="citazionale", gravita="media", certezza="da verificare",
                    titolo=f"{r['doc']}: «{r['testo']}» — probabile tipo d'atto sbagliato",
                    spiegazione=f"Con questi estremi non risulta un atto noto. Gli atti con lo stesso numero e anno sono: "
                                f"{elenco}. Verificare se si intendeva uno di questi.",
                    citazioni=[_cita(r)], origine="rilevatore:norme"))
                continue
        if art:
            etichetta = f"art. {art[0]}{'-' + art[1].lower() if art[1] else ''}{', c. ' + art[2] if art[2] else ''}" \
                        f"{', lett. ' + art[3] if art[3] else ''} {etichetta}"
        if kb and kb.get("abrogato_dal"):
            # citato per un atto successivo all'abrogazione?
            s, e = frase(r["p"], r["a"], massimo=300)
            nella_frase = [d_ for d_, *_ in date_in(r["p"][s:e])]
            dopo = [d_ for d_ in nella_frase if d_ >= date.fromisoformat(kb["abrogato_dal"])]
            frase_t = r["p"][max(0, min(s, r["a"] - 120)):e]     # "d.lgs. " spezza le frasi: guardo anche prima
            anni = [int(x) for x in re.findall(r"\b(?:19|20)\d{2}\b", frase_t.replace(r["testo"], ""))]
            esplicito = re.search(r"previgent|abrogat|in vigenza|all'epoca|allora vigent|già vigent",
                                  r["p"][max(0, r["a"] - 80):r["b"] + 40], re.I)
            storico = esplicito or (anni and max(anni) < date.fromisoformat(kb["abrogato_dal"]).year)
            if esplicito:
                dopo = []
            if not nella_frase and not storico:     # nessuna data né richiamo storico: vale la data del documento
                dd = _data_documento(docs[r["doc"]])
                dopo = [dd] if dd and dd >= date.fromisoformat(kb["abrogato_dal"]) else []
            stato = "difforme" if dopo else "conforme"
            fonti and fonti.registra("norme", etichetta, f"abrogato dal {kb['abrogato_dal']} ({kb['abrogato_da']})",
                                     stato, r["doc"], dettaglio="citato per atti successivi" if dopo else
                                     "citato per atti anteriori all'abrogazione: coerente ratione temporis")
            if dopo:
                out.append(Rilievo(
                    id=f"NO{len(out) + 1}", tipo="citazionale", gravita="media", certezza="da verificare",
                    titolo=f"{r['doc']}: {etichetta} richiamato per un atto del {dopo[0]:%d/%m/%Y}, dopo l'abrogazione",
                    spiegazione=f"La norma risulta abrogata dal {kb['abrogato_dal']} ({kb['abrogato_da']}). Va verificata "
                                "la disciplina transitoria applicabile.", citazioni=[_cita(r, True)],
                    origine="rilevatore:norme"))
            continue
        if art and fonti is not None and r["chiave"] in _KB and _KB[r["chiave"]].get("urn"):
            urn = f"{_KB[r['chiave']]['urn']}~art{art[0]}{art[1] or ''}"
            a_ = fonti.normattiva_articolo(urn)
            dati = a_.get("dati") or {}
            if not a_.get("presente") or not dati:
                fonti.registra("normattiva", etichetta, "articolo non consultato (fonte non raggiunta o non in cache)",
                               "non consultata", r["doc"], a_["url"])
                continue
            comma = ".".join(x for x in (art[2], art[3]) if x)
            testo_comma = (dati.get("commi") or {}).get(comma) or (dati.get("commi") or {}).get(art[2] or "", "")
            if (art[2] or art[3]) and not testo_comma:
                fonti.registra("normattiva", etichetta, "comma o lettera non presenti nel testo vigente", "difforme",
                               r["doc"], a_["url"], a_["consultata"], a_["via"])
                out.append(Rilievo(
                    id=f"NO{len(out) + 1}", tipo="citazionale", gravita="alta", certezza="da verificare",
                    titolo=f"{r['doc']}: {etichetta} non trovato nel testo vigente", citazioni=[_cita(r, True)],
                    spiegazione="Il comma o la lettera citati non compaiono nel testo dell'articolo registrato da Normattiva.",
                    origine="rilevatore:norme"))
                continue
            soglia = (dati.get("soglie") or {}).get(comma)
            dettaglio = f"«{testo_comma[:220]}{'…' if len(testo_comma) > 220 else ''}»" if testo_comma else dati.get("rubrica", "")
            if soglia:
                s, e = max(0, r["a"] - 600), min(len(r["p"]), r["b"] + 600)
                importi = [(numero(m.group(1)), m) for m in _IMPORTO.finditer(r["p"][s:e])]
                if importi:
                    val, m = importi[0]
                    ok = val < soglia
                    fonti.registra("normattiva", etichetta, f"soglia {soglia:,.0f} €; importo nel documento {val:,.2f} €",
                                   "conforme" if ok else "difforme", r["doc"], a_["url"], a_["consultata"], a_["via"], dettaglio)
                    if not ok:
                        out.append(Rilievo(
                            id=f"NO{len(out) + 1}", tipo="numerica", gravita="alta",
                            titolo=f"{r['doc']}: importo {val:,.2f} € oltre la soglia di {etichetta}",
                            spiegazione=f"La norma citata ammette l'affidamento solo sotto {soglia:,.0f} €.",
                            citazioni=[_cita(r), Citazione(r["doc"], esatto(r["p"], s + m.start(), s + m.end()))],
                            origine="rilevatore:norme", fonte="esterna",
                            esterne=[ProvaEsterna("normattiva", urn, f"soglia {soglia} €", True, a_["url"], a_["consultata"], a_["via"])]))
                    continue
            fonti.registra("normattiva", etichetta, dati.get("rubrica", "articolo presente"), "conforme", r["doc"],
                           a_["url"], a_["consultata"], a_["via"], dettaglio)
    return out
