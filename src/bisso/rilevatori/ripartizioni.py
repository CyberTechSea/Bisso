"""Ripartizioni che non tornano: quote di uno stesso totale che superano il 100%, o parti «di cui» che superano il tutto.

Due forme frequenti in offerte, capitolati, piani finanziari e progetti:
  - elenchi di percentuali della stessa base, vicine tra loro («30% dell'importo contrattuale… 40% dell'importo
    contrattuale… 40% dell'importo contrattuale»): la somma non può superare il 100%;
  - un totale con le sue parti («massimo di 80 punti, di cui 50 tabellari e 30 discrezionali»; «120.000 €, di cui
    70.000 € per il personale e 60.000 € per le attrezzature»): le parti non possono superare il totale.

Sotto il 100% non è un errore in sé (può mancare una voce o essere un saldo implicito): si segnala solo il
superamento, che è un errore aritmetico certo.
"""
from __future__ import annotations

import re

from ..affermazioni import leggi_numero, lingua
from ..modello import Citazione, Rilievo
from ._testo import esatto

_NUM = r"(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d+)?)"
_QUOTA = re.compile(_NUM + r"\s?%\s?(?:dell[’'a ]\s?|del\s|of\s(?:the\s)?)([^\n.;,()]{3,60}?)(?=\s(?:a|al|alla|entro|per|come|da|in|at|on|upon|after|to)\b|[.;,(\n])",
                    re.IGNORECASE)
_DI_CUI = re.compile(r"(?:massimo\s(?:di\s)?|totale\s(?:di\s)?|pari\sa\s|complessiv[oi]\s(?:di\s)?|up\sto\s|total\sof\s)?"
                     + _NUM + r"\s?(punti|points|€|euro|eur|mesi|months|giorni|days|ore|hours|%)?[^\n;]{0,40}?,?\s(?:di\scui|of\swhich)\s"
                     r"((?:(?:sino\sa\s|fino\sa\s|up\sto\s)?" + _NUM + r"\s?[^\d\n;.]{0,40}?(?:,\s|\se\s|\sand\s)?){2,6})", re.IGNORECASE)
_PARTI = re.compile(_NUM)


# basi che si ripartiscono: importi, budget, punteggi. «90% del tempo» a luglio e «47% del tempo» a gennaio non
# sono quote di uno stesso totale.
_BASI = re.compile(r"\b(importo|totale|budget|costo|costi|corrispettivo|prezzo|valore|finanziamento|contributo|fondi|"
                   r"punteggio|spesa|anticipo|canone|amount|total|cost|costs|funding|grant|price|fee|contract|contratto)\b",
                   re.IGNORECASE)


def _base(s: str) -> str:
    return re.sub(r"\s+", " ", s.lower()).strip(" ’'")


_MAX_DICH = re.compile(r"(?:massimo\s(?:di\s)?|max(?:imum)?\s(?:of\s)?|fino\sa\s|up\sto\s)(\d{1,3})\s?(?:punti|points)",
                       re.IGNORECASE)
_CRITERIO = re.compile(r"^\s*([A-Z]{1,2}\d{1,2})\s*(?=\s|$)")


def _tabelle_punteggi(k, p):
    """Tabelle dei criteri di valutazione: la somma dei «punti max» dei criteri contro il massimo dichiarato.

    Legge il testo con le colonne conservate (pdftotext -layout): cerca un'intestazione con «Punti» e, sotto,
    «MAX»/«massimo»; prende i numeri allineati a quella colonna sulle righe dei criteri (C1, C2… / A1…)."""
    out = []
    righe = p.split("\n")
    for h, riga in enumerate(righe):
        if not re.search(r"\bcriteri", riga, re.I) or "punti" not in riga.lower():
            continue
        sotto = righe[h + 1] if h + 1 < len(righe) else ""
        m = re.search(r"\b(MAX|max|Max|massimo)\b", sotto) or re.search(r"\b(MAX|max)\b", riga)
        if not m:
            continue
        col = m.start() if m.string is sotto else m.start()
        valori, ids, fine = [], [], h + 2
        for j in range(h + 2, min(len(righe), h + 200)):
            r = righe[j]
            if re.match(r"^[A-ZÀ-Ù][a-zà-ù]+(\s[a-zà-ù’']+){3,}", r.strip()) and not re.search(r"\s{3,}", r.strip()):
                break                                   # torna la prosa: la tabella è finita
            for n in re.finditer(r"(?<![\w.,])(\d{1,3})(?![\w.,])", r):
                if abs(n.start() - col) <= 4:
                    valori.append((int(n.group(1)), j))
            c = _CRITERIO.match(r)
            if c:
                ids.append(c.group(1))
            fine = j
        if len(valori) < 2:
            continue
        somma = sum(v for v, _ in valori)
        prima = "\n".join(righe[max(0, h - 15):h])
        dich = [int(x) for x in _MAX_DICH.findall(prima)]
        if dich and somma != dich[-1]:
            md = list(_MAX_DICH.finditer(prima))[-1]
            out.append(Rilievo(
                id="", tipo="numerica", gravita="alta",
                titolo=f"{k}: i criteri della tabella valgono {somma} punti, il testo ne dichiara {dich[-1]}",
                spiegazione=f"La colonna dei punteggi massimi ({' + '.join(str(v) for v, _ in valori)}"
                            f"{' per ' + ', '.join(ids) if len(ids) == len(valori) else ''}) somma a {somma}, ma il "
                            f"testo che introduce la tabella fissa il massimo a {dich[-1]} punti. Il punteggio "
                            f"massimo raggiungibile non è quello dichiarato.",
                citazioni=[Citazione(k, re.sub(r"\s+", " ", md.group(0)).strip())],
                origine="rilevatore:ripartizioni"))
    for i, r in enumerate(out, 1):
        r.id = f"RP{i}"
    return out


_IMP = r"(?:€|euro|eur)\s?(\d{1,3}(?:[.,]\d{3})+(?:[.,]\d+)?(?!\d)|\d+(?:[.,]\d+)?)"
_PERC_APPLICATA = re.compile(r"(\d{1,2}(?:[.,]\d+)?)\s?%\s?(?:\(\w+\s(?:per\s?cento)?\)\s)?(?:del|dell[’']|della|sul|sull[’']|of\sthe)\s?"
                             r"([^€;]{3,90}?)\s(?:e\s)?(?:precisamente\s)?(?:di\s)?(?:importo\s)?(?:pari\s(?:ad?|al)|di|equal\sto)\s"
                             + _IMP, re.IGNORECASE)
_BASE_GARA = re.compile(r"(importo|valore|prezzo)[^\n€]{0,60}?(base\s(?:d[’']asta|di\sgara|dell[’']appalto)|complessiv|"
                        r"contrattuale|totale)[^\n€\d]{0,60}?(?:€|euro)?\s?(\d{1,3}(?:[.,]\d{3})*(?:[.,]\d{2})|\d{4,}(?:[.,]\d{2})?)",
                        re.IGNORECASE)
_COMPRESI = re.compile(r"compres[io]\s(?:nell[’']|nel\s|nella\s)(?:offerta|prezzo|importo)[^\d]{0,60}?(\d+(?:[.,]\d+)?)\s?\(?\s?(?:€|euro)",
                       re.IGNORECASE)
_OFFERTA_TOT = re.compile(r"(?:valore\s(?:dell[’'])?offerta|prezzo\s(?:a\scorpo|offerto|complessivo))(?:[^\d\n]{0,20}?lotto\s\d+)?[^\d\n]{0,40}?\n?[^\d\n]{0,40}?"
                          r"(\d+(?:[.,]\d+)?)\s?\(?\s?(?:€|euro)", re.IGNORECASE)


def _percentuali_applicate(k, testo, lng, tutto=None):
    """«pari al 2% del prezzo base … € 2.812,11»: la cifra deve essere quella percentuale di una base del fascicolo."""
    out = []
    basi = []
    for m in _BASE_GARA.finditer(tutto or testo):
        try:
            basi.append(leggi_numero(m.group(3), lng)[0])
        except ValueError:
            pass
    basi = sorted({b for b in basi if b >= 1000})
    if not basi:
        return out
    for m in _PERC_APPLICATA.finditer(testo):
        try:
            perc = leggi_numero(m.group(1), lng)[0]
            val = leggi_numero(m.group(3), lng)[0]
        except ValueError:
            continue
        if not re.search(r"importo|prezzo|base|valore|contratt|appalto|offert", m.group(2), re.I):
            continue
        attesi = [perc / 100 * b for b in basi]
        if any(abs(val - a) <= max(1.0, 0.005 * a) for a in attesi):
            continue
        elenco = "; ".join(f"{perc:g}% di {b:,.2f} = {a:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                           for b, a in zip(basi, attesi))
        out.append(Rilievo(
            id="", tipo="numerica", gravita="alta", certezza="da verificare",
            titolo=f"{k}: {perc:g}% indicato pari a {m.group(3)} €, che non è il {perc:g}% di nessuna base del documento",
            spiegazione=f"Il testo applica il {perc:g}% e dichiara {m.group(3)} €. Con le basi d'importo dichiarate nel "
                        f"documento il risultato sarebbe: {elenco}. La cifra o la percentuale sono sbagliate (spesso: "
                        f"una cifra rimasta da un'altra gara).",
            citazioni=[Citazione(k, re.sub(r"\s+", " ", m.group(0)).strip())], origine="rilevatore:ripartizioni"))
    return out


def _compresi_nel_tutto(k, testo, lng):
    """«costi … compresi nell'offerta: 15,00 €» con un'offerta di 0,10 €: la parte non può superare il tutto."""
    out = []
    tot = list(_OFFERTA_TOT.finditer(testo))
    if not tot:
        return out
    try:
        tutto = leggi_numero(tot[0].group(1), lng)[0]
    except ValueError:
        return out
    for m in _COMPRESI.finditer(testo):
        try:
            parte = leggi_numero(m.group(1), lng)[0]
        except ValueError:
            continue
        if parte > tutto * 1.000001:
            out.append(Rilievo(
                id="", tipo="numerica", gravita="alta",
                titolo=f"{k}: costi «compresi nell'offerta» ({parte:g} €) superiori all'offerta stessa ({tutto:g} €)",
                spiegazione=f"Una voce dichiarata compresa nell'offerta vale {parte:g} €, ma il valore dell'offerta è "
                            f"{tutto:g} €: la parte supera il tutto. Offerta da sottoporre a verifica di congruità, o "
                            f"una delle due cifre è sbagliata.",
                citazioni=[Citazione(k, re.sub(r"\s+", " ", tot[0].group(0)).strip()),
                           Citazione(k, re.sub(r"\s+", " ", m.group(0)).strip())],
                origine="rilevatore:ripartizioni"))
    return out


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    out: list[Rilievo] = []
    for k, d in docs.items():
        lng0 = lingua(d.testo)
        out.extend(_tabelle_punteggi(k, d.testo))
        for p in d.pagine:
            out.extend(_percentuali_applicate(k, p, lng0, d.testo))
        out.extend(_compresi_nel_tutto(k, d.testo, lng0))      # il testo che introduce la tabella può stare nella pagina prima
    for k, d in docs.items():
        lng = lingua(d.testo)
        for p in d.pagine:
            # quote della stessa base, a non più di 700 caratteri l'una dall'altra
            quote = []
            for m in _QUOTA.finditer(p):
                try:
                    v = leggi_numero(m.group(1), lng)[0]
                except ValueError:
                    continue
                if not _BASI.search(m.group(2)):
                    continue
                quote.append((m.start(), m.end(), v, _base(m.group(2)), m))
            gruppi: list[list] = []
            for q in quote:
                for g in gruppi:
                    if g[-1][3] == q[3] and q[0] - g[-1][1] < 700:
                        g.append(q)
                        break
                else:
                    gruppi.append([q])
            for g in gruppi:
                if len(g) < 2:
                    continue
                somma = sum(x[2] for x in g)
                if somma > 100.0 + 1e-6:
                    elenco = " + ".join(f"{x[2]:g}%" for x in g)
                    out.append(Rilievo(
                        id=f"RP{len(out) + 1}", tipo="numerica", gravita="alta",
                        titolo=f"{k}: le quote «{g[0][3]}» sommano al {somma:g}%",
                        spiegazione=f"Le quote della stessa base, elencate di seguito, sommano a {elenco} = {somma:g}%: "
                                    f"più del totale. Una delle percentuali è sbagliata.",
                        citazioni=[Citazione(k, esatto(p, x[0], x[1])) for x in g],
                        origine="rilevatore:ripartizioni"))
            # totale «di cui» parti
            for m in _DI_CUI.finditer(p):
                try:
                    tot = leggi_numero(m.group(1), lng)[0]
                    parti = [leggi_numero(x.group(0), lng)[0] for x in _PARTI.finditer(m.group(3))
                             if not m.group(3)[:x.start()].rstrip().endswith("(")          # «18 uomini (37%)»
                             and not m.group(3)[x.end():x.end() + 2].lstrip().startswith("%")]
                    if len(parti) < 2:
                        continue
                except ValueError:
                    continue
                if len(parti) >= 2 and sum(parti) > tot * 1.000001:
                    out.append(Rilievo(
                        id=f"RP{len(out) + 1}", tipo="numerica", gravita="alta",
                        titolo=f"{k}: le parti superano il totale ({' + '.join(f'{x:g}' for x in parti)} > {tot:g})",
                        spiegazione=f"Il totale dichiarato è {tot:g}, ma le parti «di cui» sommano a {sum(parti):g}.",
                        citazioni=[Citazione(k, esatto(p, m.start(), m.end()))], origine="rilevatore:ripartizioni"))
    for i, r in enumerate(out, 1):
        r.id = f"RP{i}"
    return out
