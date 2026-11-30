"""Rinvii pendenti: tabelle, figure e allegati citati nel testo ma mai definiti nel fascicolo."""
from __future__ import annotations

import re

from ..modello import Citazione, Rilievo

_TIPO = {"tabella": "Tabella", "tab.": "Tabella", "table": "Tabella", "figura": "Figura", "fig.": "Figura",
         "figure": "Figura", "allegato": "Allegato", "annex": "Allegato"}
_RIF = re.compile(r"\b(Tabella|Tab\.|Table|Figura|Fig\.|Figure|Allegato|Annex)\s+([A-Z]\b|\d+)")
_DEF = re.compile(r"^[\s#*>_-]*(Tabella|Tab\.|Table|Figura|Fig\.|Figure|Allegato|Annex)\s+([A-Z]|\d+)\s*(?:\([^)]{0,30}\)\s*)?[.:–—-]",
                  re.MULTILINE)
_DIDASCALIA_SOLA = re.compile(r"^\s*(Tabella|Table|Figura|Figure)\s+(\d+)\s*$", re.MULTILINE)   # «Tabella 3» da sola su una riga
_DEF_MAIUSC = re.compile(r"^\s*(TABELLA|TAB\.|TABLE|FIGURA|FIG\.|FIGURE)\s+(\d+)\b", re.MULTILINE)  # «TABELLA 7 VALORIZZAZIONE…»
_ESTERNO = re.compile(r"^\W{0,3}(?:della|del|dello|alla|al)\s+(?:direttiva|d\.\s?lgs|decreto|legge|convenzione|regolamento|protocollo)", re.I)
_CAMPO_ROTTO = re.compile(r"(Errore\.\s+Il\s+segnalibro\s+non\s+è\s+definito\.?|Error!\s+Bookmark\s+not\s+defined\.?|"
                          r"Errore\.\s+L'origine\s+riferimento\s+non\s+è\s+stata\s+trovata\.?|"
                          r"Error!\s+Reference\s+source\s+not\s+found\.?)", re.I)
_INDICE = re.compile(r"^\s*(\d+(?:\.\d+)*)\.?\s+([A-ZÀ-Ù][^\n.]{3,}?)\s*(?:\.{4,}|…{2,})", re.M)


_ART_PRESENTE = re.compile(r"\b(?:all[’']|dell[’']|nell[’']|l[’'])?\s?articol[oi]\s(\d{1,3})(?:[^.;\n]{0,40}?)\s(?:del|della)\s"
                           r"present[ei]\s(codice|decreto|regolamento|legge|contratto|capitolato|disciplinare|bando|"
                           r"accordo|convenzione|avviso)\b", re.IGNORECASE)
_NORMATIVI = {"codice", "decreto", "regolamento", "legge"}
_TIPI_DOC = ("capitolato", "disciplinare", "contratto", "bando", "convenzione", "accordo", "avviso", "lettera di invito",
             "relazione", "offerta", "regolamento", "decreto", "codice")


def _tipo_documento(d, caso, k) -> str:
    """Il tipo del documento, dal titolo assegnato nel caso o dalle prime righe del testo."""
    testa = " ".join([((caso.documenti.get(k, {}) or {}).get("titolo", "") if caso is not None else ""), d.titolo,
                      d.testo[:300]]).lower()
    for t in _TIPI_DOC:
        if t in testa:
            return t
    return ""


def _chiave(tipo: str, num: str) -> tuple[str, str]:
    return _TIPO[tipo.lower()], num.upper()


def _frammento(testo: str, a: int, b: int, prima=45, dopo=15) -> str:
    riga_s, riga_e = testo.rfind("\n", 0, a) + 1, testo.find("\n", b)
    riga_e = len(testo) if riga_e < 0 else riga_e
    s, e = max(riga_s, a - prima), min(riga_e, b + dopo)
    while s > 0 and not testo[s - 1].isspace():   # parole intere
        s += 1
        if s >= a:
            s = a
            break
    while e < riga_e and not testo[e].isspace() and e - b < dopo + 15:
        e += 1
    return testo[s:e].strip()


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    definiti = set()
    for d in docs.values():
        for p in d.pagine:
            definiti |= {_chiave(t, n) for t, n in _DEF.findall(p)}
            definiti |= {_chiave(t, n) for t, n in _DEF_MAIUSC.findall(p)}
            definiti |= {_chiave(t, n) for t, n in _DIDASCALIA_SOLA.findall(p)}
        # Markdown e LaTeX numerano da soli le figure: la n-esima immagine incorporata è la Figura n
        if d.percorso.suffix.lower() in (".md", ".markdown", ".qmd", ".rmd", ".tex"):
            n_fig = len(re.findall(r"!\[[^\]]*\]\(", d.testo)) + d.testo.count("\\begin{figure")
            n_tab = d.testo.count("\\begin{table")
            definiti |= {("Figura", str(i)) for i in range(1, n_fig + 1)}
            definiti |= {("Tabella", str(i)) for i in range(1, n_tab + 1)}
        for t, n in re.findall(_RIF.pattern, d.titolo, re.I):   # il titolo di un documento vale come definizione
            definiti.add(_chiave(t.capitalize() if t.lower() in _TIPO else t, n.upper()))
    if caso is not None:
        for meta in caso.documenti.values():
            for t, n in re.findall(_RIF.pattern, meta.get("titolo", ""), re.I):
                definiti.add(_chiave(t, n.upper()))
    out, visti = [], set()
    for k, d in docs.items():
        for p in d.pagine:
            for m in _RIF.finditer(p):
                ch = _chiave(*m.groups())
                if ch in definiti or (k, ch) in visti or _ESTERNO.match(p[m.end():m.end() + 30]):
                    continue
                visti.add((k, ch))
                allegato = ch[0] == "Allegato"
                out.append(Rilievo(
                    id=f"RV{len(out) + 1}", tipo="rinvio", gravita="bassa" if allegato else "media",
                    certezza="da verificare" if allegato else "alta",
                    titolo=(f"{k}: Allegato {ch[1]} citato ma non caricato nel fascicolo" if allegato
                            else f"{k}: {ch[0]} {ch[1]} citata ma assente"),
                    spiegazione=(f"Il testo rinvia all'Allegato {ch[1]}, che non è tra i documenti caricati: può essere un "
                                 f"documento esterno (piattaforma, modulistica) o un allegato mancante." if allegato else
                                 f"Il testo rinvia a {ch[0]} {ch[1]}, che non è definita in nessun documento del fascicolo "
                                 f"(nessuna didascalia o titolo «{ch[0]} {ch[1]}»)."),
                    citazioni=[Citazione(k, _frammento(p, m.start(), m.end()))], origine="rilevatore:rinvii"))
    # chiavi bibliografiche di Markdown/Pandoc ([@chiave]) e LaTeX (\cite{chiave}) assenti dal file .bib caricato
    chiavi_bib = set()
    for d in docs.values():
        if d.percorso.suffix.lower() == ".bib":
            chiavi_bib |= set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", d.testo))
    if chiavi_bib:
        for k, d in docs.items():
            if d.percorso.suffix.lower() not in (".md", ".markdown", ".qmd", ".rmd", ".tex", ".txt", ".pdf", ".docx"):
                continue                # nel codice @ è un decoratore, non una citazione
            corpo = d.testo.split("---", 2)[2] if d.testo.startswith("---") and d.testo.count("---") >= 2 else d.testo
            usate = re.findall(r"(?<![\w.])@([A-Za-z][\w:\-]*\w)", corpo)
            for g in re.findall(r"\\cite[tp]?\*?(?:\[[^\]]*\])*\{([^}]+)\}", corpo):
                usate += [x.strip() for x in g.split(",")]
            for chiave in dict.fromkeys(usate):
                if chiave not in chiavi_bib and "." not in chiave:
                    out.append(Rilievo(
                        id=f"RV{len(out) + 1}", tipo="rinvio", gravita="media",
                        titolo=f"{k}: la chiave bibliografica {chiave} non è nel file .bib",
                        spiegazione="Il testo cita una chiave che il file bibliografico caricato non definisce: in "
                                    "compilazione diventa un riferimento vuoto.",
                        citazioni=[Citazione(k, "@" + chiave if "@" + chiave in corpo else chiave)],
                        origine="rilevatore:rinvii"))
    # rinvii ad articoli «del presente …»: l'articolo deve esistere in qualche documento del fascicolo, e un
    # capitolato che parla di «presente codice» ha copiato il testo da una norma
    articoli = set()
    for d in docs.values():
        articoli |= {int(n) for n in re.findall(r"(?im)^\W{0,4}(?:art\.|articolo|art)\s*(\d{1,3})\b", d.testo)}
    for k, d in docs.items():
        tipo_doc = _tipo_documento(d, caso, k)
        visti_art = set()
        for p in d.pagine:
            for m in _ART_PRESENTE.finditer(p):
                n, cosa = int(m.group(1)), m.group(2).lower()
                if cosa in _NORMATIVI and tipo_doc and tipo_doc not in _NORMATIVI:
                    out.append(Rilievo(
                        id=f"RV{len(out) + 1}", tipo="rinvio", gravita="media", certezza="da verificare",
                        titolo=f"{k}: rinvio all'articolo {n} «del presente {cosa}» in un {tipo_doc}",
                        spiegazione=f"Il documento è un {tipo_doc}, ma rinvia all'articolo {n} «del presente {cosa}»: "
                                    f"quasi certamente una frase copiata da una norma senza adattarla. Va indicata la "
                                    f"norma (es. «del d.lgs. …») a cui l'articolo appartiene.",
                        citazioni=[Citazione(k, _frammento(p, m.start(), m.end()))], origine="rilevatore:rinvii"))
                elif cosa not in _NORMATIVI and n not in articoli and (k, n) not in visti_art:
                    visti_art.add((k, n))
                    out.append(Rilievo(
                        id=f"RV{len(out) + 1}", tipo="rinvio", gravita="media",
                        titolo=f"{k}: rinvio all'articolo {n} «del presente {cosa}», che nel fascicolo non c'è",
                        spiegazione=f"Nessun documento caricato ha un articolo {n} (né «Art. {n}» né «Articolo {n}» a "
                                    f"inizio riga)" + (f"; il {tipo_doc} non numera affatto i suoi articoli"
                                                       if not articoli else "") + ". Il rinvio è a vuoto, oppure manca "
                                    f"il documento a cui si riferisce.",
                        citazioni=[Citazione(k, _frammento(p, m.start(), m.end()))], origine="rilevatore:rinvii"))
    # campi di Word rotti e indice non aggiornato
    import difflib
    for k, d in docs.items():
        for p in d.pagine:
            for m in _CAMPO_ROTTO.finditer(p):
                out.append(Rilievo(
                    id=f"RV{len(out) + 1}", tipo="rinvio", gravita="media",
                    titolo=f"{k}: riferimento interno rotto («{m.group(1)}»)",
                    spiegazione="Un campo automatico del programma di scrittura (indice, rimando, segnalibro) non trova più "
                                "il suo bersaglio: di solito un titolo cambiato senza aggiornare l'indice.",
                    citazioni=[Citazione(k, _frammento(p, m.start(), m.end(), prima=70))], origine="rilevatore:rinvii"))
        testo = d.testo
        elenco = [(n, t.strip(), m) for m in _INDICE.finditer(testo) for n, t in [m.groups()]]
        # numeri di paragrafo usati due volte nell'indice per titoli diversi
        per_num = {}
        for n, t, m in elenco:
            per_num.setdefault(n, []).append(t)
        for n, ts in per_num.items():
            if len(set(x.lower() for x in ts)) > 1:
                out.append(Rilievo(
                    id=f"RV{len(out) + 1}", tipo="terminologica", gravita="bassa",
                    titolo=f"{k}: il numero di paragrafo {n} è usato per due titoli diversi",
                    spiegazione=f"Nell'indice il numero {n} compare per «{ts[0]}» e per «{ts[1]}»: numerazione doppia.",
                    citazioni=[Citazione(k, ts[0]), Citazione(k, ts[1])], origine="rilevatore:rinvii"))
        voci = {n: (t, m) for n, t, m in elenco if len(per_num[n]) == 1}
        intestazioni = {}
        for h in re.finditer(r"^[ \t]{0,4}(\d+(?:\.\d+)*)\.?\s+([A-ZÀ-Ù][^\n]{3,120})$", testo, re.M):   # titoli allineati a sinistra
            riga = h.group(2)
            if re.search(r"\.{4,}|\s{3,}", riga) or riga.rstrip().endswith((".", ";", ",")) or \
                    not re.match(r"[A-ZÀ-Ù][a-zà-ùA-ZÀ-Ù’' ]{3}", riga):
                continue                    # righe d'indice, di tabella o frasi, non titoli
            intestazioni.setdefault(h.group(1), []).append(re.sub(r"\s+", " ", riga).strip())
        sfasati = []
        for n, (t, mi) in voci.items():
            titoli = intestazioni.get(n, [])
            if not titoli:
                continue
            sim = lambda x: difflib.SequenceMatcher(None, t.lower(), x.lower()[:len(t) + 20]).ratio()
            migliore = max(titoli, key=sim)
            if sim(migliore) >= 0.75 or any(x.lower().startswith(t.lower()[:20]) for x in titoli):
                continue
            maiusc = [x for x in titoli if x.isupper()] or [migliore]
            # il titolo dell'indice esiste nel testo con un altro numero? allora la numerazione è sfasata
            altrove = [m for m, ts in intestazioni.items() if m != n and any(sim(x) >= 0.75 for x in ts)]
            if altrove:
                sfasati.append((n, t, altrove[0], maiusc[0]))
                continue
            if not re.search(r"[a-zà-ù]", maiusc[0][:30]) or len(maiusc[0]) < 90:
                out.append(Rilievo(
                    id=f"RV{len(out) + 1}", tipo="terminologica", gravita="bassa",
                    titolo=f"{k}: l'indice chiama §{n} «{t}», il testo «{maiusc[0][:70]}»",
                    spiegazione="Il titolo nell'indice non corrisponde al titolo del paragrafo nel testo: indice non aggiornato.",
                    citazioni=[Citazione(k, t), Citazione(k, maiusc[0][:80])], origine="rilevatore:rinvii"))
        if sfasati:
            n, t, m, testo_n = sfasati[0]
            out.append(Rilievo(
                id=f"RV{len(out) + 1}", tipo="terminologica", gravita="bassa",
                titolo=f"{k}: indice sfasato rispetto al testo da §{n} ({len(sfasati)} paragrafi)",
                spiegazione=f"Dall'indice §{n} è «{t}», ma nel testo quel titolo è al §{m}, e il §{n} è «{testo_n[:70]}». "
                            f"Un paragrafo è stato aggiunto o tolto senza aggiornare l'indice; lo sfasamento riguarda "
                            f"{len(sfasati)} voci.",
                citazioni=[Citazione(k, t), Citazione(k, testo_n[:80])], origine="rilevatore:rinvii"))
    return out
