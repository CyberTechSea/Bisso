"""Motore di confronto generico: allinea le affermazioni di tutti i documenti e segnala quelle che non tornano.

Funziona su qualunque genere (offerte, bandi, progetti, manoscritti, report, codice) perché non cerca frasi
note: estrae importi, percentuali, quantità, durate, date, conteggi, versioni e parametri con la loro voce
(vedi affermazioni.py), poi confronta ogni coppia con la stessa grandezza e una voce abbastanza simile.

Tre esiti per ogni coppia allineata:
  concordi       i valori coincidono, anche tenendo conto dell'arrotondamento (45% e 45,3% concordano);
  discordi       stessa voce, stessa grandezza, stesso periodo e stessi soggetti, valori incompatibili;
  componente     un valore riferito a più soggetti (A e B) coincide con quello di uno solo di essi, e non con
                 la somma: il caso «il costo complessivo di Alfa e Beta è quello di Alfa».

Non tutte le coppie simili sono confrontabili. Due regole evitano i falsi allarmi più comuni:
  - soggetti diversi: se le due voci nominano nomi propri diversi (Napoli e Ischia), non sono la stessa voce;
  - periodi diversi: se le frasi citano anni diversi (2025 e 2026), i valori possono legittimamente cambiare.

Certezza: «alta» solo se le due voci sono identiche (stesse parole di contenuto, almeno due, stessi nomi);
altrimenti «da verificare». Il registro di tutti i confronti (anche i concordi) finisce nei risultati:
dice al revisore che cosa è stato controllato, non solo che cosa non torna.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from itertools import combinations

from ..affermazioni import Affermazione, compatibili, estrai, lingua, radice
from ..modello import Citazione, Rilievo

REGISTRO: dict = {}

SOGLIA = 0.6            # somiglianza minima tra voci (Jaccard pesato con l'IDF)
INFO_MIN = 1.0          # informazione minima delle parole in comune (somma degli IDF normalizzati): «in data» non basta
MAX_GRUPPO = 12
# parole che descrivono l'unità e non la voce: non contano nella somiglianza
_UNITARIE = {"durata": {"MESI", "ANNI", "GIORNI"}, "importo": {"IMPORTO", "VALORE"},
             "percentuale": set(), "quantita": set(), "data": set(), "conteggio": set(),
             "versione": {"VERSIONE"}, "parametro": set()}
_ETICHETTE = {"importo": "importo", "percentuale": "percentuale", "quantita": "quantità", "durata": "durata",
              "data": "data", "conteggio": "numero", "versione": "versione", "parametro": "parametro"}


def _pesi(affs: list[Affermazione]) -> dict[str, float]:
    df = defaultdict(int)
    docs = defaultdict(set)
    for a in affs:
        for w in a.parole:
            df[w] += 1
            docs[w].add(a.doc)
    n = max(1, len(affs))
    return {w: math.log(1 + n / c) for w, c in df.items()}


def _parole(a: Affermazione) -> frozenset[str]:
    return a.parole - _UNITARIE.get(a.tipo, set())


def somiglianza(a: Affermazione, b: Affermazione, pesi: dict[str, float]) -> float:
    pa, pb = _parole(a), _parole(b)
    if not pa or not pb:
        return 0.0
    inter = sum(pesi.get(w, 1.0) for w in pa & pb)
    unione = sum(pesi.get(w, 1.0) for w in pa | pb)
    return inter / unione if unione else 0.0


# testo contro codice: un solo concetto tecnico in comune basta (il codice dice «dt», il testo «timestep»)
_TECNICI = {"TIMESTEP", "OUTPUT", "SEED", "ALPHA", "EPOCHE", "LEARNRATE", "BATCH", "SOGLIA", "ITERAZ", "INIZIO", "FINE",
            "DURATA", "PARTICELLE", "RILASCIO"}
_EVENTI = {"INIZIO", "FINE", "SCADENZA", "PRESENTAZIONE", "CONSEGNA", "RILASCIO", "avvi", "inizi", "start", "fine", "end", "conclus",
           "complet", "firm", "sottosc", "stipul", "signed", "sign", "aggiud", "award", "pubblic", "publis", "collaud",
           "approv", "efficac", "decorr", "effect", "esecuz", "kick", "chius", "clos", "camp", "sampl", "CAMPIONI",
           "rilev", "survey", "submit", "inviat", "ricev", "receiv", "accept"}


def confrontabili(a: Affermazione, b: Affermazione, n_comuni: int = 0) -> str | None:
    """None se la coppia è confrontabile, altrimenti il motivo per cui non lo è."""
    if a.ident and b.ident and not (a.ident & b.ident):
        return "atti o partizioni diversi"
    if a.tipo == "data" and not (a.ident & b.ident) and not (_parole(a) & _parole(b) & _EVENTI):
        return "date senza evento in comune"
    if (a.elenco and b.nomi and b.nomi < a.elenco) or (b.elenco and a.nomi and a.nomi < b.elenco):
        return "parte di un elenco"     # «1 switch per SPIN» contro «2 switch (SPIN e ISASI)»
    if a.nomi and b.nomi and not (a.nomi & b.nomi):
        return "soggetti diversi"
    if (a.nomi - b.nomi) and (b.nomi - a.nomi):
        return "soggetti diversi"
    if a.anni and b.anni and not (a.anni & b.anni):
        return "periodi diversi"
    return None


def _fmt(a: Affermazione) -> str:
    v = a.valore
    if a.tipo == "importo":
        return (f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")).removesuffix(",00") + f" {a.dimensione}"
    if a.tipo == "durata":
        if v >= 365 and abs(v / 365.25 - round(v / 365.25)) < 0.02:
            return f"{round(v / 365.25):g} anni"
        if v >= 28:
            return f"{v / 30.4375:.3g} mesi"
        return f"{v:.3g} giorni"
    if a.tipo == "percentuale":
        return f"{v:g}%"
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


class _Insiemi:
    def __init__(self):
        self.p = {}

    def trova(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def unisci(self, a, b):
        self.p[self.trova(a)] = self.trova(b)


def allinea(docs, caso=None, soglia: float = SOGLIA, stesso_documento: bool = False, versioni: bool = False):
    """Estrae, allinea e confronta. Restituisce (affermazioni, coppie) dove ogni coppia è
    (a, b, somiglianza, esito) con esito in concordi | discordi | <motivo per cui non è confrontabile>."""
    from ..ingest import linguaggio
    affs: list[Affermazione] = []
    codice, lingue = set(), {}
    for k, d in docs.items():
        e_codice = bool(linguaggio(d.percorso)) and d.percorso.suffix.lower() not in (".md", ".txt", ".tex", ".rmd", ".qmd")
        if e_codice:
            codice.add(k)
        lingue[k] = "codice" if e_codice else lingua(d.testo)
        affs.extend(estrai(k, d.pagine, None if e_codice else lingue[k], codice=e_codice))
    pesi = _pesi(affs)
    # nel codice ogni programma ha il suo spazio dei nomi: due file si confrontano solo se stanno nella stessa
    # cartella o se uno include l'altro (INCLUDE, #include, import)
    inclusi = defaultdict(set)
    for k in codice:
        d = docs[k]
        for m in re.finditer(r"(?im)^\s*(?:include|#\s*include|%include)\s+[<\"']?([\w./\\-]+)", d.testo):
            inclusi[k].add(m.group(1).replace("\\", "/").split("/")[-1].lower())

    def collegati(x, y):
        if x not in codice or y not in codice:
            return True
        px, py = docs[x].percorso, docs[y].percorso
        return (px.parent == py.parent or py.name.lower() in inclusi[x] or px.name.lower() in inclusi[y])
    blocchi = defaultdict(list)
    for i, a in enumerate(affs):
        for w in _parole(a):
            blocchi[(a.tipo, a.dimensione, w)].append(i)
    viste, coppie = set(), []
    for (tipo, dim, w), idx in blocchi.items():
        if len(idx) > 400:          # parola troppo comune per fare da chiave: le coppie vere hanno anche altre parole
            continue
        for i, j in combinations(idx, 2):
            if (i, j) in viste:
                continue
            viste.add((i, j))
            a, b = affs[i], affs[j]
            if a.doc == b.doc and (not stesso_documento or (a.pagina == b.pagina and abs(a.inizio - b.inizio) < 300)):
                continue
            if caso is not None:
                ga, gb = ((caso.documenti.get(x.doc) or {}).get("gruppo") for x in (a, b))
                if ga and gb and ga != gb:
                    continue        # offerte di concorrenti diversi: valori diversi sono normali, non incoerenze
            if not versioni and caso is not None and "versione_precedente" in (caso.ruolo(a.doc), caso.ruolo(b.doc)):
                continue            # le differenze tra versioni le registra il rilevatore delle versioni
            if a.citazione == b.citazione and a.testo_valore == b.testo_valore:
                continue            # la stessa frase ripetuta (intestazioni, piè di pagina)
            if not collegati(a.doc, b.doc):
                continue            # programmi diversi: la stessa costante può avere un altro significato
            if a.tipo == "parametro" and isinstance(a.valore, float) and isinstance(b.valore, float):
                va, vb = int(a.valore), int(b.valore)
                if va > 255 and va >> 8 == vb or vb > 255 and vb >> 8 == va:
                    continue        # 3521h e 35h: lo stesso servizio scritto come AX o come AH
            s = somiglianza(a, b, pesi)
            comuni = _parole(a) & _parole(b)
            # il lato codice deve essere coperto per intero: «release_dt» non è «dt»
            lato_codice = a if a.doc in codice else b
            tecnico = ((a.doc in codice) != (b.doc in codice) and bool(comuni & _TECNICI)
                       and _parole(lato_codice) <= comuni)
            info = sum(pesi.get(w, 1.0) for w in comuni) / math.log(1 + len(affs))
            # tra lingue diverse solo i concetti bilingui si incontrano: la somiglianza attesa è più bassa
            sg = soglia - 0.15 if {lingue[a.doc], lingue[b.doc]} == {"it", "en"} else soglia
            forte = tecnico or (s >= sg and len(comuni) >= 2 and info >= INFO_MIN)
            # allineamento debole: voci brevi quasi uguali («Profondità 5 m» e «profondità di 5 m»). Basta per
            # registrare un riscontro concorde, non per dare l'allarme: due «profondità» possono essere due stazioni.
            corte = len(_parole(a)) <= 2 and len(_parole(b)) <= 2
            debole = not forte and s >= 0.8 and len(comuni) >= 1 and (info >= INFO_MIN / 2 or (corte and s >= 0.9))
            if not (forte or debole):
                continue
            motivo = confrontabili(a, b, len(comuni))
            if motivo is None and compatibili(a, b):
                esito = "concordi"
            elif motivo is None:
                esito = "discordi" if forte else "discordi deboli"
            elif motivo == "date senza evento in comune" and compatibili(a, b) and len(comuni) >= 3:
                esito = "concordi"      # stessa data con la stessa frase: riscontro sì, allarme no
            else:
                esito = motivo
            coppie.append((i, j, s, esito))
    return affs, coppie, pesi


def _componenti(affs, pesi, docs_principali):
    """Valori riferiti a più soggetti che coincidono con quello di uno solo (e non con la somma)."""
    out = []
    per_dim = defaultdict(list)
    for i, a in enumerate(affs):
        if a.tipo in ("importo", "quantita", "conteggio", "durata"):
            per_dim[(a.tipo, a.dimensione)].append(i)
    for idx in per_dim.values():
        for i in idx:
            a = affs[i]
            if len(a.elenco) < 2:
                continue
            per_nome = {}
            for j in idx:
                b = affs[j]
                if j == i or len(b.nomi & a.elenco) != 1 or len(b.nomi) > 2:
                    continue
                if (b.anni and a.anni and not (a.anni & b.anni)):
                    continue
                nomi_r = {radice(n) for n in a.nomi | b.nomi}
                comuni = (_parole(a) & _parole(b)) - nomi_r
                if not comuni and len(_parole(b) - nomi_r) > 2:
                    continue            # b parla d'altro: non è l'etichetta di quel soggetto
                nome = next(iter(b.nomi & a.elenco))
                per_nome.setdefault(nome, []).append((j, comuni))
            if len(per_nome) < 2:
                continue
            # un valore per soggetto: il primo trovato in un altro documento, altrimenti nello stesso
            scelti = {}
            for nome, cand in per_nome.items():
                cand.sort(key=lambda x: (affs[x[0]].doc == a.doc, -len(x[1])))
                scelti[nome] = cand[0][0]
            somma = sum(affs[j].valore for j in scelti.values())
            if abs(somma - a.valore) <= max(a.precisione, 1e-9) * len(scelti) + 0.005 * abs(somma):
                out.append((i, list(scelti.values()), "somma"))
                continue
            uguali = [j for j in scelti.values() if compatibili(a, affs[j])]
            if len(uguali) == 1 and all(affs[j].valore > 0 for j in scelti.values()):
                out.append((i, list(scelti.values()), "componente"))
    return out


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    REGISTRO.clear()
    par = (caso.parametri or {}).get("confronti", {}) if caso is not None else {}
    affs, coppie, pesi = allinea(docs, caso, par.get("soglia", SOGLIA), par.get("stesso_documento", False),
                                 par.get("versioni", False))
    principali = set(caso.per_ruolo("principale", "allegato")) if caso is not None else set(docs)
    # gruppi: stessa voce (unione delle coppie confrontabili)
    ins = _Insiemi()
    for i, j, s, esito in coppie:
        if esito in ("concordi", "discordi"):
            ins.unisci(i, j)
    gruppi = defaultdict(set)
    for i, j, s, esito in coppie:
        if esito in ("concordi", "discordi"):
            gruppi[ins.trova(i)].update((i, j))
    sim = {(i, j): s for i, j, s, _ in coppie}
    out: list[Rilievo] = []
    per_tipo = defaultdict(lambda: {"affermazioni": 0, "coppie": 0, "concordi": 0, "discordi": 0, "discordi deboli": 0,
                                    "escluse": 0})
    for a in affs:
        per_tipo[a.tipo]["affermazioni"] += 1
    for i, j, s, esito in coppie:
        t = per_tipo[affs[i].tipo]
        t["coppie"] += 1
        t[esito if esito in ("concordi", "discordi", "discordi deboli") else "escluse"] += 1
    for membri in gruppi.values():
        membri = sorted(membri, key=lambda x: (affs[x].doc not in principali, affs[x].doc, affs[x].pagina, affs[x].inizio))
        if len(membri) > MAX_GRUPPO:
            continue
        # classi di valori compatibili
        classi: list[list[int]] = []
        for x in membri:
            for c in classi:
                if compatibili(affs[c[0]], affs[x]):
                    c.append(x)
                    break
            else:
                classi.append([x])
        if len(classi) < 2:
            continue
        # serve almeno una coppia discorde diretta (non solo per transitività)
        discordi = [(i, j) for i, j, s, e in coppie if e == "discordi" and i in membri and j in membri]
        if not discordi:
            continue
        a0 = affs[classi[0][0]]
        scelte = [c[0] for c in classi[:4]]
        identiche = all(_parole(affs[x]) == _parole(a0) and affs[x].nomi == a0.nomi for x in scelte) and len(_parole(a0)) >= 2
        doc_diversi = len({affs[x].doc for x in scelte}) > 1
        elenco = "; ".join(f"{affs[x].doc} p. {affs[x].pagina}: {_fmt(affs[x])}" for x in scelte)
        voce = " ".join(sorted(w.lower() for w in _parole(a0)))[:80]
        smax = max(sim.get((min(i, j), max(i, j)), 0) for i, j in discordi)
        tocca_principale = any(affs[x].doc in principali for x in scelte)
        gravita = "alta" if (a0.tipo in ("importo", "data", "durata") and doc_diversi and smax >= 0.8
                             and tocca_principale) else "media"
        out.append(Rilievo(
            id=f"CF{len(out) + 1}", tipo="numerica", gravita=gravita,
            titolo=f"Valore diverso ({_ETICHETTE[a0.tipo]}) per la stessa voce "
                   f"{'in documenti diversi' if doc_diversi else 'nello stesso documento'}: «{a0.citazione[:60]}»",
            spiegazione=(f"La stessa voce compare con valori incompatibili, anche tenendo conto dell'arrotondamento: "
                         f"{elenco}. Somiglianza delle voci {smax:.2f}"
                         f"{', voci identiche' if identiche else ''}. Soggetti e periodo di riferimento coincidono "
                         f"(nessun nome proprio o anno diverso nelle frasi). Va chiarito quale valore vale, o perché "
                         f"sono due grandezze diverse con lo stesso nome."),
            citazioni=[Citazione(affs[x].doc, affs[x].citazione) for x in scelte],
            origine="rilevatore:confronti", certezza="alta" if identiche else "da verificare"))
    # famiglie di costanti: tre o più costanti diverse tra gli stessi due file sono un solo problema
    # (un'intestazione copiata e poi divergente), non tre
    gruppi_cost = defaultdict(list)
    for r in out:
        docs_r = tuple(sorted({c.doc for c in r.citazioni}))
        if len(docs_r) == 2 and "parametro" in r.titolo:
            gruppi_cost[docs_r].append(r)
    for docs_r, rs in gruppi_cost.items():
        if len(rs) < 3:
            continue
        for r in rs:
            out.remove(r)
        voci = "; ".join(f"{r.citazioni[0].testo} / {r.citazioni[1].testo}" for r in rs[:8])
        out.append(Rilievo(
            id="", tipo="numerica", gravita="alta", certezza="alta" if all(r.certezza == "alta" for r in rs) else "da verificare",
            titolo=f"{len(rs)} costanti con lo stesso nome e valori diversi tra {docs_r[0]} e {docs_r[1]}",
            spiegazione=f"Gli stessi nomi sono definiti con valori diversi nei due file: {voci}"
                        f"{'…' if len(rs) > 8 else ''}. Spesso è una copia diventata divergente: va stabilito quale dei "
                        f"due file ha i valori giusti.",
            citazioni=[c for r in rs[:4] for c in r.citazioni[:2]], origine="rilevatore:confronti"))
    for i, r in enumerate(out, 1):
        r.id = f"CF{i}"
    # aggregati uguali a una sola componente
    for i, js, esito in _componenti(affs, pesi, principali):
        a = affs[i]
        if esito == "somma":
            per_tipo[a.tipo]["somme_concordi"] = per_tipo[a.tipo].get("somme_concordi", 0) + 1
            continue
        uguale = next(j for j in js if compatibili(a, affs[j]))
        altri = [j for j in js if j != uguale]
        elenco = "; ".join(f"{affs[j].doc} p. {affs[j].pagina}: {_fmt(affs[j])}" for j in js)
        somma = sum(affs[j].valore for j in js)
        b = Affermazione(**{**a.__dict__, "valore": somma})
        out.append(Rilievo(
            id=f"CF{len(out) + 1}", tipo="numerica", gravita="alta",
            titolo=f"Un valore riferito a {' e '.join(sorted(a.elenco))} coincide con quello di una sola parte",
            spiegazione=(f"«{a.citazione}» ({a.doc} p. {a.pagina}) vale {_fmt(a)}, che è il valore della sola voce "
                         f"«{affs[uguale].citazione}» ({affs[uguale].doc}). Le altre parti nominate valgono: {elenco}; "
                         f"la somma sarebbe {_fmt(b)}. Se il valore deve coprire tutti i soggetti nominati, una parte "
                         f"manca."),
            citazioni=[Citazione(a.doc, a.citazione), Citazione(affs[uguale].doc, affs[uguale].citazione)]
                      + [Citazione(affs[j].doc, affs[j].citazione) for j in altri[:2]],
            origine="rilevatore:confronti", certezza="da verificare"))
    # verificabilità: quanti valori del principale trovano un riscontro concorde in un altro documento
    val_pr = [i for i, a in enumerate(affs) if a.doc in set(caso.per_ruolo("principale") if caso is not None else [])
              and a.tipo != "versione"]
    risc = {x for i, j, s_, e in coppie if e == "concordi" and affs[i].doc != affs[j].doc for x in (i, j)}
    REGISTRO.update({"valori_principale": len(val_pr), "con_riscontro": sum(i in risc for i in val_pr),
                     "per_tipo": dict(per_tipo), "affermazioni": len(affs),
                     "coppie": len(coppie), "rilievi": len(out),
                     "esempi_concordi": [
                         {"a": f"{affs[i].doc} p.{affs[i].pagina}: {affs[i].citazione}",
                          "b": f"{affs[j].doc} p.{affs[j].pagina}: {affs[j].citazione}", "somiglianza": round(s, 2)}
                         for i, j, s, e in coppie if e == "concordi" and affs[i].doc != affs[j].doc][:40]})
    return out
