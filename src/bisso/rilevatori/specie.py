"""Nomi scientifici: stato tassonomico su WoRMS e coerenza con le famiglie dichiarate nel testo.

Escono verso WoRMS solo i nomi (mai il testo). Un nome «unaccepted» non è un errore grave: è un sinonimo
da aggiornare. Una specie attribuita a una famiglia che non compare nell'elenco dichiarato è una contraddizione.
"""
from __future__ import annotations

import re

from ..modello import Citazione, ProvaEsterna, Rilievo
from ._testo import esatto, frase

_BINOMIO = re.compile(r"\b([A-Z][a-z]{2,})\s+(spp?\.|[a-z]{3,})\b")
_GENERE = re.compile(r"\bgener[ie]\s+([A-Z][a-z]{3,})(?:\s*(?:,|e|ed)\s*([A-Z][a-z]{3,}))*")
_FAMIGLIE = re.compile(r"\b([A-Z][a-z]+idae)\b")
_LATINO = re.compile(r"(a|us|um|is|ae|i|es|ica|osa|ata|ina|ella|oides|ensis|ii|ula|or|x|ops|ra|on|ea|ia|ix)$")
_PAROLE = {"della", "delle", "dello", "degli", "dei", "con", "tra", "fra", "alla", "alle", "allo", "una", "uno", "non",
           "sia", "era", "sono", "nella", "nelle", "negli", "nel", "sul", "sulla", "per", "che", "come", "anche", "dalla",
           "dai", "dal", "agli", "ai", "inizia", "cambia", "evidenzia", "presenta", "pertanto", "quindi"}
_STOP = {"Il", "La", "Le", "Lo", "Gli", "In", "Per", "Con", "Nel", "Nella", "Dalla", "Della", "Tale", "Questa", "Tabella",
         "Figura", "Stazione", "Zona", "Area", "Isola", "Regione", "Direttiva", "Carta", "Marine", "Water", "Sub",
         "Fondali", "Comune", "Comuni", "Rete", "Prot", "Art", "Linee", "Scheda", "Elemento", "Sistema", "Convenzione",
         "Protocollo", "Strategia", "Golfo", "Mar", "Mare", "Coordinatore",
         "Responsabile", "Gruppo", "Dott", "Arch", "Cap", "Ing", "Prof", "Firmato", "Analisi", "Indagine", "Sono",
         "Non", "Si", "Ai", "Alla", "Una", "Uno", "Ogni", "Dal", "Dai", "Tra", "Fra", "Sulla", "Sul", "Nei"}


def candidati(docs) -> dict[str, list]:
    """nome -> [(doc, pagina, inizio, fine)]: binomi dall'aspetto latino e generi introdotti da «genere/generi»."""
    out: dict[str, list] = {}
    for k, d in docs.items():
        for ip, p in enumerate(d.pagine, 1):
            for m in _BINOMIO.finditer(p):
                g, sp = m.groups()
                if g in _STOP:
                    continue
                if sp.startswith("sp"):
                    out.setdefault(g, []).append((k, ip, m.start(), m.end()))
                elif _LATINO.search(sp) and not sp.endswith(("zione", "mente")):
                    out.setdefault(f"{g} {sp}", []).append((k, ip, m.start(), m.end()))
            for m in _GENERE.finditer(p):
                for g in re.findall(r"[A-Z][a-z]{3,}", m.group(0)):
                    out.setdefault(g, []).append((k, ip, m.start(), m.end()))
    # Filtro contro la prosa: l'epiteto di un vero binomio compare quasi solo dopo il suo genere (o la sua
    # abbreviazione «P. oceanica»); una parola italiana («della», «densa», «mista») compare anche da sola.
    testo = "\n".join(d.testo for d in docs.values())
    tenuti = {}
    for n, v in out.items():
        if " " not in n:
            tenuti[n] = v
            continue
        g, ep = n.split()
        if ep in _PAROLE:
            continue
        tutte = len(re.findall(rf"\b{re.escape(ep)}\b", testo))
        legate = len(re.findall(rf"\b(?:{re.escape(g)}|{g[0]}\.)\s+{re.escape(ep)}\b", testo))
        if tutte - legate <= 1:
            tenuti[n] = v
    return tenuti


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    if fonti is None:
        return []
    cand = candidati(docs)
    if not cand:
        return []
    ris = fonti.worms_molti(list(cand))
    out: list[Rilievo] = []
    rec = {n: v["dati"] for n, v in ris["voci"].items() if v["presente"]}
    if ris["mancanti"]:
        fonti.registra("worms", f"{len(ris['mancanti'])} nomi candidati", "fonte non raggiunta e nomi non in cache: "
                       + ", ".join(ris["mancanti"][:12]) + ("…" if len(ris["mancanti"]) > 12 else ""), "non consultata")
    for n, pos in cand.items():
        x = rec.get(n)
        k, ip, a, b = pos[0]
        if not x:
            continue                      # non è un taxon (o non marino): nessun rilievo, nessun rumore
        cons, via = ris["voci"][n]["consultata"], ris["voci"][n].get("via", "")
        url = f"https://www.marinespecies.org/aphia.php?p=taxdetails&id={x['AphiaID']}"
        p = docs[k].pagine[ip - 1]
        trovato = x.get("scientificname") or n
        if x.get("match_type", "exact") != "exact":
            # refuso: il nome scritto non esiste, il più vicino sì
            fonti.registra("worms", n, f"nessun nome identico; il più vicino è {trovato} ({x['match_type']})"
                           + (f", oggi {x['valid_name']}" if x["valid_name"] != trovato else ""), "difforme", k, url, cons, via)
            out.append(Rilievo(
                id=f"SP{len(out) + 1}", tipo="terminologica", gravita="media",
                titolo=f"{k}: «{n}» non esiste in WoRMS; probabile refuso di {trovato}",
                spiegazione=f"Il confronto approssimato di WoRMS (TAXAMATCH, {x['match_type']}) riconduce il nome a {trovato}"
                            + (f", il cui nome valido oggi è {x['valid_name']}." if x["valid_name"] != trovato else ".")
                            + " Un nome scritto male non si ritrova nei cataloghi e nelle banche dati di occorrenze.",
                citazioni=[Citazione(k, esatto(p, a, b))], origine="rilevatore:specie", fonte="esterna",
                esterne=[ProvaEsterna("worms", n, f"{x['match_type']} → {trovato}", True, url, cons, via)]))
            continue
        if x["status"] == "accepted":
            fonti.registra("worms", n, f"accettato · {x['family']}", "conforme", k, url, cons, via)
            continue
        fonti.registra("worms", n, f"{x['status']} → nome valido {x['valid_name']}", "difforme", k, url,
                       cons, via)
        out.append(Rilievo(
            id=f"SP{len(out) + 1}", tipo="terminologica", gravita="bassa",
            titolo=f"{k}: «{n}» non è il nome accettato (WoRMS: {x['valid_name']})",
            spiegazione=f"WoRMS registra «{n}» come {x['status']}; il nome valido è {x['valid_name']} "
                        f"(AphiaID {x.get('valid_AphiaID') or x['AphiaID']}). Non cambia i risultati, ma va aggiornato.",
            citazioni=[Citazione(k, esatto(p, a, b))], origine="rilevatore:specie", fonte="esterna",
            esterne=[ProvaEsterna("worms", n, f"status {x['status']}", True, url, cons, via)]))
    # famiglie dichiarate in un elenco vs famiglie delle specie animali nominate nello stesso documento
    for k, d in docs.items():
        for ip, p in enumerate(d.pagine, 1):
            for m in re.finditer(r"famiglie\s*\(([^)]+)\)", p):
                dichiarate = set(_FAMIGLIE.findall(m.group(1)))
                if len(dichiarate) < 2:
                    continue
                for n, pos in cand.items():
                    x = rec.get(n) or {}
                    fam = x.get("family") or ""
                    # solo le specie nominate vicino all'elenco (stesso paragrafo o il successivo)
                    mie = [pp for pp in pos if pp[0] == k and pp[1] == ip and abs(pp[2] - m.start()) < 1200]
                    if not mie or not fam.endswith("idae") or fam in dichiarate:
                        continue
                    _, ipp, a, b = mie[0]
                    out.append(Rilievo(
                        id=f"SP{len(out) + 1}", tipo="contraddizione", gravita="media", certezza="da verificare",
                        titolo=f"{k}: {n} appartiene a {fam}, assente dall'elenco delle famiglie",
                        spiegazione="Il testo elenca le famiglie censite; WoRMS colloca la specie nominata in un'altra "
                                    "famiglia. Verificare se la specie fa parte del censimento.",
                        citazioni=[Citazione(k, esatto(p, m.start(), m.end())),
                                   Citazione(k, esatto(d.pagine[ipp - 1], a, b))], origine="rilevatore:specie"))
    return out
