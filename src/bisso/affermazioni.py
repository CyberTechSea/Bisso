"""Affermazioni confrontabili: estrae da ogni documento i valori con la loro voce e li normalizza.

Un'affermazione è «questa voce vale tanto»: un importo, una percentuale, una quantità con unità, una durata,
una data, un conteggio, una versione, un parametro. Ognuna porta con sé:
  - il valore normalizzato (euro, metri, giorni, data ISO...) e la precisione dichiarata (le cifre scritte);
  - la voce: le parole di contenuto attorno al valore, ridotte a radici e, per i termini più comuni,
    a concetti bilingui (costo = cost, mesi = months), così un documento italiano si confronta con uno inglese;
  - i nomi propri vicini (sedi, enti, prodotti), che servono a distinguere «la stessa voce per due soggetti
    diversi» da «la stessa voce con due valori diversi»;
  - il tratto di testo esatto da citare, che il verificatore poi ritrova nel documento.

Niente modello linguistico: regole esplicite, in italiano e in inglese, e lingua stimata per documento
(decide come leggere «1.234» e «1,234»).
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date

# ---------------------------------------------------------------- lingua e numeri

_SPIA_IT = set("il lo la gli le di del della dei delle che per con non sono una nel nella alla anche come più".split())
_SPIA_EN = set("the of and to in is that for with are this be by on from which as an or not have".split())


def lingua(testo: str) -> str:
    parole = re.findall(r"[a-zà-ù]+", testo[:200000].lower())
    it = sum(w in _SPIA_IT for w in parole)
    en = sum(w in _SPIA_EN for w in parole)
    return "en" if en > it * 1.2 else "it"


def leggi_numero(x: str, lng: str = "it") -> tuple[float, int]:
    """Valore e numero di decimali scritti. Gestisce 1.234,56 (it), 1,234.56 (en), 1 234,5 e 1’234."""
    x = x.replace(" ", "").replace(" ", "").replace(" ", "").replace("’", "").replace("'", "")
    gruppi = re.split(r"[.,]", x)
    if len(gruppi) > 2 and len(gruppi[-1]) != 3 and all(len(g) == 3 for g in gruppi[1:-1]):
        # «7,000,00» o «7.000.00»: scritto male, ma l'ultimo separatore è chiaramente quello dei decimali
        return float("".join(gruppi[:-1]) + "." + gruppi[-1]), len(gruppi[-1])
    if len(gruppi) > 2 and not all(len(g) == 3 for g in gruppi[1:]):
        return float("nan"), 0              # illeggibile («1,2,3»): non entra in nessun confronto
    if "," in x and "." in x:
        dec = "," if x.rfind(",") > x.rfind(".") else "."
    elif "," in x:
        dec = "." if (lng == "en" and re.fullmatch(r"\d{1,3}(,\d{3})+", x)) else ","
        if lng == "it" and re.fullmatch(r"\d{1,3}(,\d{3}){2,}", x):
            dec = "."
    elif "." in x:
        dec = "," if (x.count(".") > 1 or (lng == "it" and re.fullmatch(r"[1-9]\d{0,2}\.\d{3}", x))) else "."
    else:
        dec = "."
    mig = "," if dec == "." else "."
    x = x.replace(mig, "")
    if dec == ",":
        x = x.replace(",", ".")
    decimali = len(x.split(".")[1]) if "." in x else 0
    return float(x), decimali


_NUM = r"(?<![\w.,])(\d{1,3}(?:[.,  ’']\d{3})+(?:[.,]\d+)?|\d+(?:[.,]\d+)?)(?![\w])"
_MOLT = {"mila": 1e3, "thousand": 1e3, "k": 1e3, "migliaia": 1e3, "milioni": 1e6, "milione": 1e6, "million": 1e6,
         "millions": 1e6, "mln": 1e6, "m": 1e6, "mio": 1e6, "miliardi": 1e9, "miliardo": 1e9, "billion": 1e9,
         "bn": 1e9, "mld": 1e9}

# unità: simbolo -> (dimensione, fattore verso l'unità di base)
_UNITA = {
    "mm": ("lunghezza", 1e-3), "cm": ("lunghezza", 1e-2), "m": ("lunghezza", 1.0), "km": ("lunghezza", 1e3),
    "metri": ("lunghezza", 1.0), "metres": ("lunghezza", 1.0), "meters": ("lunghezza", 1.0),
    "chilometri": ("lunghezza", 1e3), "kilometres": ("lunghezza", 1e3), "kilometers": ("lunghezza", 1e3),
    "m²": ("superficie", 1.0), "m2": ("superficie", 1.0), "mq": ("superficie", 1.0), "ha": ("superficie", 1e4),
    "ettari": ("superficie", 1e4), "hectares": ("superficie", 1e4), "km²": ("superficie", 1e6), "km2": ("superficie", 1e6),
    "mg": ("massa", 1e-6), "g": ("massa", 1e-3), "kg": ("massa", 1.0), "t": ("massa", 1e3), "tonnellate": ("massa", 1e3),
    "tonnes": ("massa", 1e3), "tons": ("massa", 1e3),
    "ml": ("volume", 1e-3), "mL": ("volume", 1e-3), "L": ("volume", 1.0), "litri": ("volume", 1.0), "litres": ("volume", 1.0),
    "liters": ("volume", 1.0), "m³": ("volume", 1e3), "m3": ("volume", 1e3),
    "kbps": ("banda", 1e3), "mbps": ("banda", 1e6), "gbps": ("banda", 1e9), "mbit/s": ("banda", 1e6), "gbit/s": ("banda", 1e9),
    "kb": ("dati", 1e3), "mb": ("dati", 1e6), "gb": ("dati", 1e9), "tb": ("dati", 1e12), "pb": ("dati", 1e15),
    "kw": ("potenza", 1e3), "mw": ("potenza", 1e6), "kwh": ("energia", 1e3), "mwh": ("energia", 1e6),
    "°c": ("temperatura", 1.0), "psu": ("salinita", 1.0),
}
# durate in giorni
_DURATE = {"secondi": 1 / 86400, "seconds": 1 / 86400, "s": 1 / 86400, "minuti": 1 / 1440, "minutes": 1 / 1440,
           "min": 1 / 1440, "ore": 1 / 24, "ora": 1 / 24, "hours": 1 / 24, "hour": 1 / 24, "h": 1 / 24,
           "giorni": 1, "giorno": 1, "gg": 1, "days": 1, "day": 1, "settimane": 7, "settimana": 7, "weeks": 7,
           "week": 7, "mesi": 30.4375, "mese": 30.4375, "months": 30.4375, "month": 30.4375,
           "anni": 365.25, "anno": 365.25, "years": 365.25, "year": 365.25}
_VALUTE = {"€": "EUR", "eur": "EUR", "euro": "EUR", "euros": "EUR", "k€": "EUR", "m€": "EUR",
           "$": "USD", "usd": "USD", "dollars": "USD", "£": "GBP", "gbp": "GBP", "chf": "CHF"}
_MESI = {**{m: i for i, m in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre "
                                       "novembre dicembre".split(), 1)},
         **{m: i for i, m in enumerate("january february march april may june july august september october "
                                       "november december".split(), 1)},
         **{m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}}

# ---------------------------------------------------------------- voci

_STOP = set("""il lo la i gli le un una uno di a da in con su per tra fra del della dei delle dello degli al alla ai alle
nel nella nei nelle sul sulla e o ed che non è sono come anche ogni pari circa oltre fino entro sino questo questa
quale quali cui si se ne essere stato stata viene vengono può possono deve devono totale complessivo complessiva
previsto prevista previsti previste ovvero ossia nonché inoltre mentre dove quando presso
the a an of and to for in on at by with from as is are was were be been being that this these those which who or
not no it its per about approximately around up than over under within into out total overall each all any our
their we they has have had will would can could may might should must also only both between among
iva esclusa escluso inclusa incluso oneri vat excl incl datetime date data time timestamp np pd self none true false
str int float return def var val""".split())
# concetti bilingui: radice -> concetto (così «costo» e «cost» si incontrano)
_CONCETTI = {
    "cost": "COSTO", "costo": "COSTO", "costi": "COSTO", "spesa": "COSTO", "spese": "COSTO", "expens": "COSTO",
    "prezzo": "PREZZO", "prezzi": "PREZZO", "price": "PREZZO", "canon": "CANONE", "fee": "CANONE", "fees": "CANONE",
    "budget": "BUDGET", "bilanc": "BUDGET", "finanz": "FINANZ", "fundin": "FINANZ", "fund": "FINANZ",
    "contrib": "CONTRIB", "grant": "CONTRIB", "import": "IMPORTO", "amount": "IMPORTO", "valore": "VALORE", "value": "VALORE",
    "durata": "DURATA", "duratio": "DURATA", "scadenz": "SCADENZA", "deadlin": "SCADENZA", "termine": "SCADENZA",
    "partec": "PARTECIP", "partic": "PARTECIP", "soggett": "PARTECIP", "subjec": "PARTECIP", "pazien": "PAZIENTI",
    "patien": "PAZIENTI", "campio": "CAMPIONI", "sample": "CAMPIONI", "stazio": "STAZIONI", "statio": "STAZIONI",
    "siti": "SITI", "sito": "SITI", "sites": "SITI", "site": "SITI", "specie": "SPECIE", "specie": "SPECIE",
    "person": "PERSONALE", "staff": "PERSONALE", "mesi": "MESI", "months": "MESI", "month": "MESI", "anni": "ANNI",
    "years": "ANNI", "year": "ANNI", "giorni": "GIORNI", "days": "GIORNI", "sede": "SEDE", "sedi": "SEDE",
    "sedes": "SEDE", "lotto": "LOTTO", "lotti": "LOTTO", "lot": "LOTTO", "lots": "LOTTO", "rete": "RETE",
    "networ": "RETE", "banda": "BANDA", "bandwi": "BANDA", "connes": "CONNESS", "connec": "CONNESS",
    "version": "VERSIONE", "versio": "VERSIONE", "rilasc": "RILASCIO", "releas": "RILASCIO",
    "accura": "ACCURATEZZA", "accur": "ACCURATEZZA", "precis": "PRECISIONE", "rich": "RICHIESTA", "richie": "RICHIESTA",
    "request": "RICHIESTA", "offert": "OFFERTA", "offer": "OFFERTA", "ribass": "RIBASSO", "discou": "RIBASSO",
    "annual": "ANNUO", "annuo": "ANNUO", "annua": "ANNUO", "mensil": "MENSILE", "monthl": "MENSILE",
    "superf": "SUPERFICIE", "area": "SUPERFICIE", "profon": "PROFONDITA", "depth": "PROFONDITA",
    "doman": "DOMANDA", "applic": "DOMANDA", "candid": "DOMANDA", "propos": "PROPOSTA", "presen": "PRESENTAZIONE", "submis": "PRESENTAZIONE", "consegn": "CONSEGNA", "deliver": "CONSEGNA", "seed": "SEED", "soglia": "SOGLIA", "thresh": "SOGLIA", "alpha": "ALPHA", "epoch": "EPOCHE", "epoche": "EPOCHE",
    "learni": "LEARNRATE", "timest": "TIMESTEP", "dt": "TIMESTEP", "passo": "TIMESTEP", "output": "OUTPUT",
    "uscita": "OUTPUT", "partic": "PARTECIP", "particl": "PARTICELLE", "partice": "PARTICELLE", "start": "INIZIO",
    "inizio": "INIZIO", "avvio": "INIZIO", "from": "INIZIO", "dal": "INIZIO", "begin": "INIZIO", "end": "FINE",
    "fine": "FINE", "until": "FINE", "termin": "FINE", "duration": "DURATA", "runtim": "DURATA", "batch": "BATCH", "iteraz": "ITERAZ", "iterat": "ITERAZ",
}
_PAROLA = re.compile(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\-]{1,}")


def _senza_accenti(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def radice(w: str) -> str:
    w = _senza_accenti(w.lower())
    for pref in (w, w[:7], w[:6], w[:5], w[:4]):
        if pref in _CONCETTI:
            return _CONCETTI[pref]
    return w[:6].rstrip("aeiou") or w[:6]


def _identificatori(s: str) -> str:
    """Nel codice le voci sono identificatori: start_datetime, outputDt, outputdt -> parole separate."""
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    s = re.sub(r"\b([a-z]{3,})dt\b", r"\1 dt", s)
    return s.replace("_", " ")


def voce(prima: str, dopo: str, minuscole: set[str] | None = None) -> tuple[frozenset[str], frozenset[str]]:
    """Parole di contenuto (radici o concetti) e nomi propri attorno al valore.

    Un nome proprio è una parola con l'iniziale maiuscola che nel documento non compare mai in minuscolo
    (così «Bologna» a inizio riga è un nome, «Costo» a inizio frase no)."""
    minuscole = minuscole or set()
    parole, nomi = [], []

    def tratta(w, dopo_):
        if w.lower() in _STOP or (len(w) < 3 and w.lower() != "dt"):
            return False
        lw = _senza_accenti(w.lower())
        if w.isupper() and 2 <= len(w) <= 8 and lw not in _STOP:
            nomi.append(lw)
        elif w[0].isupper() and w.lower() not in minuscole and radice(w) == radice(w.lower()) and \
                not radice(w).isupper():
            nomi.append(lw)
        parole.append(radice(w))
        return True

    for m in list(_PAROLA.finditer(prima))[-7:]:
        tratta(m.group(0), False)
    n = 0
    for m in _PAROLA.finditer(dopo):
        if tratta(m.group(0), True):
            n += 1
        if n >= 5:
            break
    return frozenset(parole), frozenset(nomi)


# ---------------------------------------------------------------- affermazioni

@dataclass
class Affermazione:
    doc: str
    pagina: int
    tipo: str                 # importo, percentuale, quantita, durata, data, conteggio, versione, parametro
    dimensione: str           # EUR, lunghezza, giorni, data, conteggio:<nome>, versione, parametro:<nome>...
    valore: float | str
    precisione: float         # mezza unità dell'ultima cifra scritta, già nell'unità di base
    parole: frozenset[str]
    nomi: frozenset[str]
    citazione: str            # testo esatto da citare
    inizio: int
    fine: int
    anni: frozenset[str] = field(default_factory=frozenset)   # anni citati nella stessa frase: periodo di riferimento
    testo_valore: str = ""
    elenco: frozenset[str] = field(default_factory=frozenset)  # soggetti elencati insieme («Alfa e Beta»)
    ident: frozenset[str] = field(default_factory=frozenset)   # atti e partizioni nominati: prot. 123, lotto 2, stazione B

    def chiave(self):
        return (self.doc, self.pagina, self.inizio, self.tipo)


_RIFERIMENTO = re.compile(r"(?:tab(?:ella|le|\.)?|fig(?:ura|ure|\.)?|art(?:icolo|icle|t)?\.?|comma|pag(?:ina|e|g)?\.?|"
                          r"p\.|pp\.|sez(?:ione)?\.?|section|sect\.|cap(?:itolo)?\.?|chapter|allegato|annex|appendix|"
                          r"n\.|no\.|nr\.|num\.|lotto|lot|step|fase|phase|wp|task|d\.?lgs\.?|dpr|legge|law|eq\.|equation|"
                          r"ref\.|punto|item|riga|line|lines|righe|cig|cup|v\.)\s*$", re.IGNORECASE)
_ANNO = re.compile(r"(?<!\d)(19\d\d|20\d\d)(?!\d)")


def _confini(testo: str, a: int, b: int) -> tuple[int, int]:
    """Dove inizia e finisce la voce di un valore: dopo il valore precedente (e la sua unità), l'inizio riga o
    della frase, al massimo 90 caratteri prima; dopo, fino alla fine della frase, a un altro valore o 70 caratteri."""
    s = max(testo.rfind("\n", 0, a) + 1, a - 90)
    for sep in (". ", "; ", "! ", "? ", "\t", " | ", "  "):
        k = testo.rfind(sep, s, a)
        if k >= 0:
            s = max(s, k + len(sep))
    prec = None
    for m in re.finditer(r"\d", testo[s:a]):
        prec = m
    if prec is not None:
        j = s + prec.end()
        while j < a and (testo[j].isalnum() or testo[j] in "%€$£.,/²³°"):
            j += 1
        u = re.match(r"\s?[^\s\d,;]{1,12}", testo[j:a])           # l'unità o la valuta del valore precedente
        if u and (u.group(0).strip().lower() in _UNITA or u.group(0).strip().lower() in _DURATE
                  or u.group(0).strip().lower() in _VALUTE or u.group(0).strip().lower() in _MOLT):
            j += u.end()
        s = j
    while s < a and testo[s] in " ,;:-–—()|\t":
        s += 1
    e = testo.find("\n", b)
    e = len(testo) if e < 0 else e
    e = min(e, b + 70)
    for sep in (". ", ";", "(", "|", "\t", "  ", ":"):
        k = testo.find(sep, b, e)
        if k >= 0:
            e = k
    d = re.search(r"\d", testo[b:e])
    if d:
        e = b + d.start()
        c = testo.rfind(",", b, e)
        e = c if c > 0 else e
    return s, e


def _precisione(decimali: int) -> float:
    return 0.5 * 10 ** (-decimali)


_INTERVALLO_PRIMA = re.compile(r"(?:\b(?:tra|fra|between|from|da|dal|dai|range|ranging)\s(?:il\s|i\s|le\s)?|±\s?|\+/-\s?|\d\s?(?:-|–|÷)\s?|"
                               r"\d\s(?:e|a|and|to)\s)$", re.IGNORECASE)
_INTERVALLO_DOPO = re.compile(r"^\s?(?:(?:-|–|÷)\s?\d|(?:e|a|and|to)\s\d|±|\+/-)", re.IGNORECASE)


def _in_intervallo(testo: str, a: int, b: int) -> bool:
    """Estremi di intervalli (tra 2 e 5 m), valori con incertezza (12 ± 3): non sono affermazioni puntuali."""
    return bool(_INTERVALLO_PRIMA.search(testo[max(0, a - 14):a]) or _INTERVALLO_DOPO.match(testo[b:b + 8]))


def _crea(testo, k, pag, tipo, dim, valore, prec, a, b, lng, minuscole=None, voce_da=None, codice=False) -> Affermazione | None:
    if tipo not in ("data", "versione") and _in_intervallo(testo, a, b):
        return None
    if tipo not in ("data", "versione") and testo[max(0, a - 2):a].strip() == "(":
        return None                     # «(40 ore in aula, 20 online)»: scomposizione o precisazione tra parentesi
    s, e = _confini(testo, a, b)
    if voce_da is not None:
        s = voce_da
    prima, dopo = testo[s:a], testo[b:e]
    if not codice and _RIFERIMENTO.search(testo[max(0, a - 14):a]):
        return None
    if codice:
        prima, dopo = _identificatori(prima), _identificatori(dopo)
    parole, nomi = voce(prima, dopo, minuscole)
    if tipo == "data" and re.search(r"\b(?:from|dal|da|dall'|since|a partire dal)\s*$", testo[max(0, a - 16):a], re.I):
        parole = parole | {"INIZIO"}
    if tipo == "data" and re.search(r"\b(?:to|al|until|fino al|entro il|through)\s*$", testo[max(0, a - 16):a], re.I):
        parole = parole | {"FINE"}
    if tipo in ("conteggio", "parametro") and not parole:
        return None
    fs, fe = _frase(testo, a)
    anni = frozenset(x for x in _ANNO.findall(testo[fs:fe]) if not (tipo == "data"))
    cit = re.sub(r"\s+", " ", testo[s:e]).strip(" ,;:-–—(|.")
    if len(cit) < 4:
        cit = re.sub(r"\s+", " ", testo[max(0, a - 25):b]).strip()
        cit = cit[cit.find(" ") + 1:] if " " in cit[:-len(testo[a:b])] else cit
    elenco = frozenset()
    for m in _ELENCO.finditer(testo[s:e]):
        membri = [_senza_accenti(x.lower()) for x in re.findall(r"[A-ZÀ-Ý][\wÀ-ÿ'’-]+", m.group(0))]
        membri = [x for x in membri if x in nomi]
        if len(membri) >= 2:
            elenco = frozenset(membri)
    riga0 = testo.rfind("\n", 0, s) + 1
    finestra = testo[max(riga0, s - 50):e]
    ident = set()
    for m in _ATTO.finditer(finestra):
        ident.add("atto:" + m.group(1).lower().rstrip(".,"))
    for m in _PARTIZIONE.finditer(finestra):
        ident.add(radice(m.group(1)) + ":" + m.group(2).lower())
    return Affermazione(k, pag, tipo, dim, valore, prec, parole, nomi, cit, a, b, anni,
                        re.sub(r"\s+", " ", testo[a:b]), elenco, frozenset(ident))


_ATTO = re.compile(r"(?:prot(?:ocollo)?\.?\s?(?:n\.?|nr\.?|num\.?)?|rep(?:ertorio)?\.?\s?n?\.?|delibera(?:zione)?\s(?:n\.?)?|"
                   r"decreto\s(?:n\.?)?|determina(?:zione)?\s(?:n\.?)?|provvedimento\s(?:n\.?)?|doi:?|cig:?|cup:?|"
                   r"ordinanza\s(?:n\.?)?|nota\s(?:prot\.?\s)?n\.?)\s?([A-Za-z0-9][\w/.-]*\d[\w/-]*)", re.IGNORECASE)
_PARTIZIONE = re.compile(r"\b(lotto|lot|wp|work\s?package|task|fase|phase|stazione|station|sito|site|transetto|transect|"
                         r"campione|sample|zona|zone|scenario|sede|plot|quadrato|quadrat|gruppo|group|braccio|arm|"
                         r"esperimento|experiment|trattamento|treatment|tabella|table|figura|figure)\s([A-Z0-9]{1,4}|[IVX]{1,4})\b",
                         re.IGNORECASE)


_NOME = r"[A-ZÀ-Ý][\wÀ-ÿ'’-]+(?:\s[A-ZÀ-Ý][\wÀ-ÿ'’-]+)?"
_ELENCO = re.compile(_NOME + r"(?:,\s" + _NOME + r")*,?\s(?:e|ed|and|&|nonché|as well as)\s" + _NOME)


def _frase(testo, pos):
    s = max(testo.rfind(". ", 0, pos), testo.rfind("\n\n", 0, pos), 0)
    e = [x for x in (testo.find(". ", pos), testo.find("\n\n", pos)) if x >= 0]
    return s, (min(e) if e else len(testo))


_RE_IMPORTO_A = re.compile(r"(€|EUR|USD|\$|£|CHF)\s?" + _NUM + r"(?:\s?(mila|migliaia|milioni|milione|mln|million|millions|"
                           r"miliardi|billion|bn|mld|k|M)\b)?", re.IGNORECASE)
_RE_IMPORTO_B = re.compile(_NUM + r"\s?(mila|migliaia|milioni|milione|mln|million|millions|miliardi|miliardo|billion|bn|mld|k|M)?"
                           r"\s?(?:di\s)?(k€|M€|€|euro|euros|EUR|USD|dollars|£|GBP|CHF)(?![a-zà-ù])", re.IGNORECASE)
_RE_PERC = re.compile(_NUM + r"\s?(%|per\s?cent(?:o)?\b|percent\b|punti percentuali|percentage points|pp\b)", re.IGNORECASE)
_UNITA_RE = "|".join(sorted((re.escape(u) for u in _UNITA), key=len, reverse=True))
_RE_QUANT = re.compile(_NUM + r"\s?(" + _UNITA_RE + r")(?![A-Za-zÀ-ÿ0-9²³])")
_DURATE_RE = "|".join(sorted(_DURATE, key=len, reverse=True))
_RE_DURATA = re.compile(_NUM + r"(?:\s?|-)(" + _DURATE_RE + r")(?![A-Za-zÀ-ÿ])", re.IGNORECASE)
_RE_DATA_NUM = re.compile(r"(?<![\d/.-])(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?![\d/.-])")
_RE_DATA_ISO = re.compile(r"(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?![\d-])")
_MESI_RE = "|".join(sorted(_MESI, key=len, reverse=True))
_RE_DATA_TXT = re.compile(r"(?<!\d)(\d{1,2})(?:°|º|st|nd|rd|th)?\s+(" + _MESI_RE + r")\.?\s+(\d{4})(?!\d)", re.IGNORECASE)
_RE_DATA_EN = re.compile(r"\b(" + _MESI_RE + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})(?!\d)", re.IGNORECASE)
_RE_VERS = re.compile(r"(?:\bv(?:ersion[e]?|ers\.)?\s?|==\s?)(\d+\.\d+(?:\.\d+)?(?:[-.]?(?:rc|beta|alpha|b|a)\d*)?)\b",
                      re.IGNORECASE)
_RE_PARAM = re.compile(r"(?<![\w.])([A-Za-z_][A-Za-z_]{1,24}(?:[ _-][A-Za-z_]{2,20})?)\s?(=|:)\s?" + r"(-?" + _NUM[len(r"(?<![\w.,])"):] + ")")
_RE_N = re.compile(r"(?<![A-Za-z])[nN]\s?=\s?(\d{1,7})(?!\d)")
_RE_CONTEGGIO = re.compile(r"(?<![\w.,%€$])(\d{1,6})\s(?!(?:" + _DURATE_RE + "|" + _UNITA_RE + r")\b)([a-zà-ù][a-zà-ù]{3,})",
                           re.IGNORECASE)


_TD_NP = re.compile(r"timedelta64\(\s*(\d+(?:\.\d+)?)\s*,\s*[\"'](D|h|m|s|W|ms)[\"']\s*\)")
_TD_PY = re.compile(r"[Tt]imedelta\(\s*(days|hours|minutes|seconds|weeks)\s*=\s*(\d+(?:\.\d+)?)")
_TD_PD = re.compile(r"[Tt]imedelta\(\s*[\"'](\d+(?:\.\d+)?)\s*(min|minutes|h|hours|d|days|s|D|H|T)[\"']")
_TD_GIORNI = {"D": 1, "d": 1, "days": 1, "h": 1 / 24, "H": 1 / 24, "hours": 1 / 24, "m": 1 / 1440, "min": 1 / 1440,
              "T": 1 / 1440, "minutes": 1 / 1440, "s": 1 / 86400, "seconds": 1 / 86400, "W": 7, "weeks": 7,
              "ms": 1 / 86400000}


_IDENTIFICATIVO = re.compile(r"(?i)\b(codice|fiscale|partita|iva|cig|cup|cui|tel|telefono|fax|pec|prot|protocollo|matricola|"
                             r"iban|cap|n)\b")


def estrai(k: str, pagine: list[str], lng: str | None = None, codice: bool = False) -> list[Affermazione]:
    lng = lng or ("en" if codice else lingua("\n".join(pagine)))
    minuscole = set(re.findall(r"(?<![A-Za-zÀ-ÿ])[a-zà-ÿ][a-zà-ÿ]{2,}", "\n".join(pagine)))
    out: list[Affermazione] = []
    for pag, testo in enumerate(pagine, 1):
        occupato: list[tuple[int, int]] = []

        def libero(a, b):
            return all(b <= x or a >= y for x, y in occupato)

        def add(af, a, b):
            if af is not None:
                out.append(af)
                occupato.append((a, b))

        # date prima dei numeri (12/03/2026 non è una frazione, 2026 non è un conteggio)
        for m in _RE_DATA_ISO.finditer(testo):
            try:
                d = date(int(m[1]), int(m[2]), int(m[3]))
            except ValueError:
                continue
            add(_crea(testo, k, pag, "data", "data", d.isoformat(), 0, m.start(), m.end(), lng, minuscole, codice=codice), m.start(), m.end())
        for m in _RE_DATA_NUM.finditer(testo):
            if not libero(m.start(), m.end()):
                continue
            g, me, a = int(m[1]), int(m[2]), int(m[3])
            if lng == "en" and me > 12 >= g:
                g, me = me, g
            try:
                d = date(a, me, g)
            except ValueError:
                continue
            add(_crea(testo, k, pag, "data", "data", d.isoformat(), 0, m.start(), m.end(), lng, minuscole, codice=codice), m.start(), m.end())
        for rx, ordine in ((_RE_DATA_TXT, "gma"), (_RE_DATA_EN, "mga")):
            for m in rx.finditer(testo):
                if not libero(m.start(), m.end()):
                    continue
                g, me, a = (m[1], m[2], m[3]) if ordine == "gma" else (m[2], m[1], m[3])
                try:
                    d = date(int(a), _MESI[me.lower().rstrip(".")], int(g))
                except (ValueError, KeyError):
                    continue
                add(_crea(testo, k, pag, "data", "data", d.isoformat(), 0, m.start(), m.end(), lng, minuscole, codice=codice), m.start(), m.end())
        # durate scritte nel codice: np.timedelta64(10, "m"), timedelta(minutes=10), pd.Timedelta("10min")
        if codice:
            for rx in (_TD_NP, _TD_PY, _TD_PD):
                for m in rx.finditer(testo):
                    v, u = (m[2], m[1]) if rx is _TD_PY else (m[1], m[2])
                    f = _TD_GIORNI[u]
                    v = float(v)
                    add(_crea(testo, k, pag, "durata", "giorni", v * f, 0.5 * f, m.start(), m.end(), lng, minuscole,
                              codice=True), m.start(), m.end())
        # costanti del C: «#define MAX_PATH 260», «#define STATUS_SUCCESS ((NTSTATUS)0x00000000L)»
        if codice:
            for m in re.finditer(r"(?m)^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w{1,60})[ \t]+\(*(?:\(\s*[A-Za-z_ ]+\s*\))?\s*"
                                 r"(-?)(0[xX][0-9A-Fa-f]+|\d+)[uUlL]*\)*[ \t]*(?:/[/*].*)?$", testo):
                try:
                    v = float(int(m.group(3), 16) if m.group(3)[:2].lower() == "0x" else int(m.group(3)))
                except ValueError:
                    continue
                v = -v if m.group(2) else v
                af = _crea(testo, k, pag, "parametro", f"parametro:{m.group(1).lower()}", v, 0.5, m.start(3), m.end(3),
                           lng, minuscole, voce_da=m.start(1), codice=True)
                if af is not None:
                    add(af, m.start(3), m.end(3))
        # costanti dell'assembly: «MAXFILES EQU 20», «BUFSIZ EQU 200H»
        if codice:
            for m in re.finditer(r"(?im)^\s*([A-Za-z_?@$][\w?@$]{1,30})\s+EQU\s+([0-9][0-9A-Fa-f]*)([HhBbDd]?)\b", testo):
                cifre, base = m.group(2), m.group(3).lower()
                try:
                    v = float(int(cifre, 16) if base == "h" else int(cifre, 2) if base == "b" else int(cifre))
                except ValueError:
                    continue
                af = _crea(testo, k, pag, "parametro", f"parametro:{m.group(1).lower()}", v, 0.5, m.start(2), m.end(3),
                           lng, minuscole, voce_da=m.start(1), codice=True)
                if af is not None:
                    add(af, m.start(2), m.end(3))
        # importi
        for rx, gi_num, gi_molt, gi_val in ((_RE_IMPORTO_A, 2, 3, 1), (_RE_IMPORTO_B, 1, 2, 3)):
            for m in rx.finditer(testo):
                if not libero(m.start(), m.end()):
                    continue
                v, dec = leggi_numero(m[gi_num], lng)
                val = m[gi_val].lower()
                molt = _MOLT.get((m[gi_molt] or "").lower(), 1.0) if m[gi_molt] else 1.0
                if m[gi_molt] == "M":
                    molt = 1e6
                if val == "k€":
                    molt = 1e3
                elif val == "m€":
                    molt = 1e6
                valuta = _VALUTE.get(val, _VALUTE.get(m[gi_val], "EUR"))
                add(_crea(testo, k, pag, "importo", valuta, v * molt, _precisione(dec) * molt, m.start(), m.end(), lng, minuscole, codice=codice),
                    m.start(), m.end())
        for m in _RE_PERC.finditer(testo):
            if not libero(m.start(), m.end()):
                continue
            v, dec = leggi_numero(m[1], lng)
            add(_crea(testo, k, pag, "percentuale", "percentuale", v, _precisione(dec), m.start(), m.end(), lng, minuscole, codice=codice),
                m.start(), m.end())
        for m in _RE_DURATA.finditer(testo):
            if not libero(m.start(), m.end()):
                continue
            u = m[2].lower()
            if u in ("s", "h", "min") and m[2] != u:   # «5 H» probabilmente non è un'ora
                continue
            v, dec = leggi_numero(m[1], lng)
            f = _DURATE[u]
            add(_crea(testo, k, pag, "durata", "giorni", v * f, _precisione(dec) * f, m.start(), m.end(), lng, minuscole, codice=codice),
                m.start(), m.end())
        for m in _RE_QUANT.finditer(testo):
            if not libero(m.start(), m.end()):
                continue
            u = m[2]
            dim, f = _UNITA.get(u) or _UNITA.get(u.lower()) or (None, None)
            if dim is None or (u in ("m", "g", "t") and not re.match(r"\s", testo[m.start(2) - 1:m.start(2)])):
                if dim is None or u not in ("m", "g", "t"):
                    continue
            v, dec = leggi_numero(m[1], lng)
            add(_crea(testo, k, pag, "quantita", dim, v * f, _precisione(dec) * f, m.start(), m.end(), lng, minuscole, codice=codice),
                m.start(), m.end())
        for m in _RE_VERS.finditer(testo):
            if not libero(m.start(), m.end()):
                continue
            add(_crea(testo, k, pag, "versione", "versione", m[1].lower(), 0, m.start(), m.end(), lng, minuscole, codice=codice), m.start(), m.end())
        for m in _RE_N.finditer(testo):
            if not libero(m.start(), m.end()):
                continue
            af = _crea(testo, k, pag, "conteggio", "conteggio:n", float(m[1]), 0.5, m.start(), m.end(), lng, minuscole, codice=codice)
            if af is not None:
                add(af, m.start(), m.end())
        for m in _RE_PARAM.finditer(testo):
            a, b = m.start(3), m.end(3)
            if codice and m.group(2) == ":":
                continue                    # «UCHAR Recipient:2» è un campo di bit, «name: 3» un'etichetta, non un valore
            if codice:
                inizio_riga = testo.rfind("\n", 0, m.start()) + 1
                if re.search(r";|//|#|\bREM\b|^\s*\*", testo[inizio_riga:m.start()]):
                    continue                # nei commenti del codice «macro type = 3» non è un'assegnazione
            if not libero(a, b) or m[1].lower() in _STOP or _IDENTIFICATIVO.search(m[1]) or len(re.sub(r"\D", "", m[3])) >= 7:
                continue                    # codici fiscali, partite IVA, telefoni, protocolli: non sono parametri
            nome = radice(m[1].split()[-1]) if " " in m[1] else radice(m[1])
            try:
                v, dec = leggi_numero(m[3].lstrip("-"), lng)
            except ValueError:
                continue
            v = -v if m[3].startswith("-") else v
            af = _crea(testo, k, pag, "parametro", f"parametro:{nome}", v, _precisione(dec), m.start(3), b, lng, minuscole, voce_da=m.start(1), codice=codice)
            if af is not None:
                add(af, a, b)
        for m in (() if codice else _RE_CONTEGGIO.finditer(testo)):     # nei commenti del codice i conteggi sono rumore
            if not libero(m.start(), m.end(1)):
                continue
            if testo[testo.rfind("\n", 0, m.start(1)) + 1:m.start(1)].strip() == "" and m[2][:1].isupper():
                continue                    # «16 TRATTAMENTO DEI DATI»: numero di paragrafo, non un conteggio
            n = int(m[1])
            nome = m[2].lower()
            if 1900 <= n <= 2100 or nome in _STOP or nome in _MESI:
                continue
            af = _crea(testo, k, pag, "conteggio", f"conteggio:{radice(nome)}", float(n), 0.5, m.start(1), m.end(1), lng, minuscole, codice=codice)
            if af is not None:
                af = Affermazione(**{**af.__dict__, "citazione": re.sub(r"\s+", " ", testo[_confini(testo, m.start(1), m.end(1))[0]:m.end(2)]).strip(" ,;:-(")})
                add(af, m.start(1), m.end(2))
    return out


def compatibili(a: Affermazione, b: Affermazione, tolleranza_rel: float = 0.0) -> bool:
    """Due valori sono compatibili se uno può essere l'arrotondamento dell'altro alle cifre scritte."""
    if isinstance(a.valore, str) or isinstance(b.valore, str):
        return a.valore == b.valore
    if a.valore != a.valore or b.valore != b.valore:      # NaN: numero illeggibile, nessun allarme
        return True
    margine = max(a.precisione, b.precisione) + 1e-9 * max(1.0, abs(a.valore), abs(b.valore))
    return abs(a.valore - b.valore) <= margine + tolleranza_rel * max(abs(a.valore), abs(b.valore))
