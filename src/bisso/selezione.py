"""Selezione sulle clausole: il rapporto dN/dS applicato ai documenti amministrativi.

In genetica una sostituzione è *sinonima* se non cambia la proteina e *non sinonima* se la cambia; il rapporto fra
i due tassi (ω = dN/dS) misura la selezione: ω < 1 sequenza conservata, ω ≈ 1 neutrale, ω > 1 cambiamento favorito.
Qui l'analogo:

  non sinonima (N)  cambia un obbligo: una soglia o una quantità, una negazione, un modale («deve», «può»),
                    un vincolo («almeno», «non inferiore», «a pena di esclusione»);
  rinvio (R)        cambia un riferimento normativo (art., comma, d.lgs.): spesso legittimo (cambio di codice),
                    quindi contato a parte;
  sinonima (S)      cambia le parole ma non l'obbligo;
  neutra            anni, date, codici (CIG, CUP), numerazione dei paragrafi: cambiano per ragioni ovvie e non contano.

Per ogni documento e ogni sezione omologa si allinea il testo con quello del parente più stretto (il documento del
corpus con cui condivide più blocchi copiati), si contano le differenze N e S, si dividono per i siti N e S
(i token di quella classe), e si calcola ω. Poiché documenti diversi hanno legittimamente importi e soglie diversi,
il segnale non è ω > 1 in assoluto ma ω molto più alto di quello della stessa sezione negli altri documenti
(rapporto con la mediana della famiglia) insieme a un test esatto di Fisher sulle differenze N contro S, con la
correzione di Benjamini–Hochberg per i confronti multipli.

È lo strumento per la domanda posta da Choi, Gulati e Scott sulle clausole standard («mutazione casuale o
progettazione?») e per i bandi su misura: chi adatta un requisito a un concorrente cambia la sostanza (N) e lascia
la forma (S) del modello.
"""
from __future__ import annotations

import copy
import math
import re
from collections import defaultdict
from difflib import SequenceMatcher

_DATA = re.compile(r"\b\d{1,2}[./-]\d{1,2}[./-]\d{2,4}\b|\b\d{1,2}\s+(?:gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|"
                   r"settembre|ottobre|novembre|dicembre)\s+\d{4}\b", re.I)
_TOKEN = re.compile(r"\d+(?:[.,]\d+)*%?|[a-zà-ÿ]+|<data>", re.I)

N_PAROLE = set("""non nessun nessuno nessuna né senza escluso esclusa esclusi escluse esclusione vietato vietata divieto
deve devono dovrà dovranno debba debbano obbligatorio obbligatoria obbligatori obbligatorie obbligo obblighi
può possono potrà potranno facoltà facoltativo facoltativa facoltativi ammesso ammessa ammessi ammesse
almeno minimo minima minimi minime massimo massima massimi massime inferiore inferiori superiore superiori
pari entro oltre fino esclusivamente solo soltanto unicamente pena decadenza revoca tutti tutte qualsiasi""".split())
R_PRIMA = set("art artt articolo articoli comma commi lett lettera allegato d lgs dlgs legge l dpr r dm decreto n".split())

# classi di equivalenza: cambiare tempo o genere non cambia l'obbligo («deve» → «dovrà» è sinonima, «deve» → «può» no)
_CLASSE_N = {}
for _gruppo, _parole in {
        "OBBLIGO": "deve devono dovrà dovranno debba debbano obbligatorio obbligatoria obbligatori obbligatorie obbligo obblighi",
        "FACOLTA": "può possono potrà potranno facoltà facoltativo facoltativa facoltativi",
        "NEGAZIONE": "non nessun nessuno nessuna né senza",
        "ESCLUSIONE": "escluso esclusa esclusi escluse esclusione vietato vietata divieto",
        "AMMESSO": "ammesso ammessa ammessi ammesse",
        "MINIMO": "almeno minimo minima minimi minime inferiore inferiori",
        "MASSIMO": "massimo massima massimi massime superiore superiori fino",
        "TERMINE": "entro oltre",
        "SOLO": "esclusivamente solo soltanto unicamente",
        "TUTTI": "tutti tutte qualsiasi"}.items():
    for _p in _parole.split():
        _CLASSE_N[_p] = _gruppo


def canonico(v: str, classe: str) -> str:
    """Il valore confrontato fra documenti: la classe per le parole d'obbligo, la radice per le altre parole."""
    if classe == "N":
        return _CLASSE_N.get(v, v)
    return v if v[0].isdigit() else re.sub(r"[aeiou]+$", "", v) or v


def pulisci(testo: str) -> str:
    """Toglie intestazioni e piè di pagina ripetuti (righe uguali, a meno dei numeri, presenti tre volte o più)."""
    righe = testo.splitlines()
    chiave = lambda r: re.sub(r"\d+", "#", r.strip().lower())
    conta = defaultdict(int)
    for r in righe:
        if r.strip():
            conta[chiave(r)] += 1
    return "\n".join(r for r in righe if not r.strip() or conta[chiave(r)] < 3)


ID_PRIMA = set("prot protocollo cig cup cpv codice tel fax cap iban partita iva pec n° nr".split())


def _classi(testo: str, posizioni: bool = False) -> list:
    """(token, classe) con classe in N, R, S, neutra; con posizioni=True anche (inizio, fine) nel testo."""
    date = [(m.start(), m.end()) for m in _DATA.finditer(testo)]
    tok = []
    j = 0
    for m in _TOKEN.finditer(testo):
        while j < len(date) and date[j][1] <= m.start():
            j += 1
        dentro = j < len(date) and date[j][0] <= m.start() < date[j][1]
        tok.append(("<data>" if dentro else m.group(0).lower(), m.start(), m.end()))
    out = []
    for i, (t, a, b) in enumerate(tok):
        prec = tok[i - 1][0] if i else ""
        if t == "<data>" or re.fullmatch(r"(19|20)\d\d", t) or re.fullmatch(r"\d{1,2}(\.\d{1,2}){1,3}", t) \
                or re.fullmatch(r"\d{5,}", t.replace(".", "")) or (prec in ID_PRIMA and t[0].isdigit()):
            c = "neutra"                   # anni, date, numerazione dei paragrafi, codici e identificativi
        elif re.fullmatch(r"\d+(?:[.,]\d+)*%?", t):
            vicini = [tok[j][0] for j in range(max(0, i - 4), i)]
            if prec in R_PRIMA or any(v in ("art", "artt", "articolo", "articoli", "comma", "commi") for v in vicini):
                c = "R"
            elif i == 0 or prec in ("pag", "pagina", "punto", "paragrafo", "sezione", "capitolo"):
                c = "neutra"
            else:
                c = "N"                    # soglie, quantità, termini in giorni, percentuali
        elif t in N_PAROLE:
            c = "N"
        elif t in R_PRIMA:
            c = "R"
        else:
            c = "S"
        out.append((t, c, a, b) if posizioni else (t, c))
    return out


def confronta_sezione(a: str, b: str) -> dict:
    """Differenze N, R, S fra due testi della stessa sezione omologa (a = parente, b = documento)."""
    ca, cb = _classi(a), _classi(b)
    ta, tb = [t for t, _ in ca], [t for t, _ in cb]
    siti = defaultdict(float)
    for _, c in ca + cb:
        siti[c] += 0.5                       # siti: media dei due testi
    diff = defaultdict(int)
    esempi = []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        sa, sb = ca[i1:i2], cb[j1:j2]
        n = max(sum(c == "N" for _, c in sa), sum(c == "N" for _, c in sb))
        r = max(sum(c == "R" for _, c in sa), sum(c == "R" for _, c in sb))
        tot = max(len([1 for _, c in sa if c != "neutra"]), len([1 for _, c in sb if c != "neutra"]))
        diff["N"] += n
        diff["R"] += r
        diff["S"] += max(tot - n - r, 0)
        if n and len(esempi) < 4:
            esempi.append({"prima": " ".join(ta[max(i1 - 4, 0):i2 + 4])[:160], "dopo": " ".join(tb[max(j1 - 4, 0):j2 + 4])[:160]})
    dN = diff["N"] / max(siti["N"], 1)
    dS = diff["S"] / max(siti["S"], 1)
    return {"N": diff["N"], "S": diff["S"], "R": diff["R"], "siti_N": siti["N"], "siti_S": siti["S"],
            "dN": dN, "dS": dS, "omega": (diff["N"] + 0.5) / max(siti["N"], 1) / ((diff["S"] + 0.5) / max(siti["S"], 1)),
            "p": fisher_maggiore(diff["N"], int(round(siti["N"])), diff["S"], int(round(siti["S"]))), "esempi": esempi}


def _lgamma_comb(n, k):
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def fisher_maggiore(a: int, na: int, b: int, nb: int) -> float:
    """Test esatto di Fisher a una coda: le differenze N sono in eccesso rispetto alle S (a su na contro b su nb)?"""
    na, nb = max(na, a), max(nb, b)
    tot, k = na + nb, a + b
    if k == 0 or tot == 0:
        return 1.0
    den = _lgamma_comb(tot, k)
    p = 0.0
    for x in range(a, min(k, na) + 1):
        if k - x > nb:
            continue
        p += math.exp(_lgamma_comb(na, x) + _lgamma_comb(nb, k - x) - den)
    return min(1.0, p)


def poisson_coda(x: int, lam: float) -> float:
    """P(X ≥ x) per X di Poisson con media lam."""
    if x <= 0:
        return 1.0
    lam = max(lam, 1e-12)
    termine, somma = math.exp(-lam), 0.0
    for i in range(x):
        somma += termine
        termine *= lam / (i + 1)
    return max(0.0, 1.0 - somma)


def benjamini_hochberg(p: list[float]) -> list[float]:
    n = len(p)
    ordine = sorted(range(n), key=lambda i: p[i])
    q = [0.0] * n
    prec = 1.0
    for r, i in reversed(list(enumerate(ordine, 1))):
        prec = min(prec, p[i] * n / r)
        q[i] = prec
    return q


def testo_sezioni(testo: str, sk) -> dict[str, str]:
    """Il testo di ogni sezione omologa (dalla fine del titolo alla sezione successiva)."""
    out = {}
    for s in sk.sezioni:
        if s.omologo and s.fine:
            out[s.omologo] = testo[s.inizio:s.fine]
    return out


CONTESTO = 4


def _siti(classi: list, posizioni: bool = False):
    """(chiave di contesto, classe, valore[, inizio, fine]) per ogni token N o S.

    Il contesto sono le parole S che precedono: le parole d'obbligo e i numeri non entrano nel contesto, così un
    obbligo cambiato non altera il contesto dei siti che seguono (altrimenti ogni scostamento N trascinerebbe con
    sé scostamenti S apparenti, e il test se ne correggerebbe da solo)."""
    out = []
    prima: list[str] = []
    n_dopo = 0                         # posizione fra le parole d'obbligo consecutive («entro 10 giorni»: entro=0, 10=1)
    for x in classi:
        t, c = x[0], x[1]
        if c == "neutra" or c == "R":
            continue
        if len(prima) >= CONTESTO:
            ctx = " ".join(prima[-CONTESTO:])
            r = (f"{ctx} ·{n_dopo}" if c == "N" else ctx, c, canonico(t, c))
            out.append(r + tuple(x[2:4]) if posizioni else r)
        if c == "S":
            prima.append(canonico(t, "S"))
            n_dopo = 0
        else:
            n_dopo += 1
    return out


def _righe_documento(d: str, sezioni_siti: dict, consenso: dict) -> list[dict]:
    """Siti conservati e scostamenti N e S di un documento, sezione per sezione."""
    righe = []
    for k, siti in sezioni_siti.items():
        cnt = {"N": [0, 0], "S": [0, 0]}                 # [siti conservati, scostamenti]
        esempi = []
        # un obbligo tolto: nello stesso contesto la famiglia ha una parola d'obbligo, il documento una parola qualsiasi
        con_n = {ctx for ctx, c, _ in siti if c == "N"}
        for ctx, c, v in siti:
            chiave_n = (k, f"{ctx} ·0", "N")
            # solo se il resto della frase coincide con quello della famiglia: «il concorrente presentare» al posto
            # di «il concorrente deve presentare»; una riformulazione qualsiasi non conta
            if c == "S" and f"{ctx} ·0" not in con_n and chiave_n in consenso and consenso.get((k, ctx, "S")) == v:
                cnt["N"][0] += 1
                cnt["N"][1] += 1
                if len(esempi) < 5:
                    esempi.append({"contesto": ctx, "famiglia": consenso[chiave_n], "documento": "(tolto) " + v})
        for ctx, c, v in siti:
            cv = consenso.get((k, ctx, c))
            if cv is None:
                continue
            cnt[c][0] += 1
            if v != cv:
                cnt[c][1] += 1
                if c == "N" and len(esempi) < 5:
                    esempi.append({"contesto": ctx, "famiglia": cv, "documento": v})
        (sN, xN), (sS, xS) = cnt["N"], cnt["S"]
        if sN + sS == 0:
            continue
        omega = ((xN + 0.5) / max(sN, 1)) / ((xS + 0.5) / max(sS, 1))
        righe.append({"documento": d, "sezione": k, "siti_N": sN, "N": xN, "siti_S": sS, "S": xS,
                      "dN": xN / max(sN, 1), "dS": xS / max(sS, 1), "omega": omega, "esempi": esempi})
    return righe


def _p(r: dict, fam: dict, fuori: bool = True) -> float:
    """p del test; i tassi di famiglia si calcolano senza il documento stesso (leave-one-out), che altrimenti
    alzerebbe da solo l'atteso con i propri scostamenti."""
    N, sN, S, sS = fam[r["sezione"]]
    if fuori:
        N, sN, S, sS = N - r["N"], sN - r["siti_N"], S - r["S"], sS - r["siti_S"]
    p0N, p0S = (N + 0.5) / (sN + 1), (S + 0.5) / (sS + 1)
    intensita = max(1.0, (r["S"] / max(r["siti_S"], 1)) / p0S)     # quanto il documento riscrive la sezione
    r["atteso_N"] = r["siti_N"] * p0N * intensita
    r["p"] = poisson_coda(r["N"], r["atteso_N"])
    return r["p"]


def analizza(testi: dict[str, str], scheletri: dict, parenti: dict[str, str] | None = None, soglia_q: float = 0.05,
             rapporto_minimo: float = 3.0, min_n: int = 2, conservazione: float = 0.8, presenza: float = 0.4) -> dict:
    """ω per documento e sezione contro il consenso della famiglia, sui soli siti conservati.

    Un sito è un contesto di parole seguito da un token N o S. È *conservato* se compare in almeno `presenza` dei
    documenti che hanno la sezione e, fra questi, almeno `conservazione` porta lo stesso valore: lì la famiglia
    non varia, e un documento che si discosta ha cambiato qualcosa che gli altri tengono fermo. I siti variabili
    (l'importo, il termine, l'oggetto: i «parametri» del modello) non contano, perché lì la variazione è attesa.
    dN = scostamenti nei siti N conservati / siti N conservati presenti; dS lo stesso per i siti S; ω = dN/dS.
    """
    sez = {k: {s: pulisci(t) for s, t in testo_sezioni(testi[k], scheletri[k]).items()} for k in testi if k in scheletri}
    # valori per sito, documento per documento
    valori = defaultdict(lambda: defaultdict(list))        # (sezione, contesto, classe) -> doc -> [valori]
    per_doc = {}
    for d, ss in sez.items():
        per_doc[d] = {}
        for k, t in ss.items():
            siti = _siti(_classi(t))
            per_doc[d][k] = siti
            for ctx, c, v in siti:
                valori[(k, ctx, c)][d].append(v)
    n_sez = defaultdict(int)
    for d, ss in sez.items():
        for k in ss:
            n_sez[k] += 1
    consenso = {}
    for key, docs in valori.items():
        k = key[0]
        if len(docs) < max(4, presenza * n_sez[k]):
            continue
        conta = defaultdict(int)
        for vs in docs.values():
            conta[max(set(vs), key=vs.count)] += 1          # un voto per documento
        v, n = max(conta.items(), key=lambda x: x[1])
        if n / len(docs) >= conservazione:
            consenso[key] = v
    righe = [r for d, ss in per_doc.items() for r in _righe_documento(d, ss, consenso)]
    per_sez = defaultdict(list)
    for r in righe:
        per_sez[r["sezione"]].append(r["omega"])
    mediana = {k: sorted(v)[len(v) // 2] for k, v in per_sez.items()}
    # tassi di famiglia per sezione; il test chiede se il documento ha più scostamenti N di quanti ne aspetteremmo
    # dal tasso di famiglia, corretto per quanto il documento riscrive quella sezione (il suo tasso S)
    fam = {}
    for k in per_sez:
        rr = [r for r in righe if r["sezione"] == k]
        fam[k] = (sum(r["N"] for r in rr), sum(r["siti_N"] for r in rr), sum(r["S"] for r in rr), sum(r["siti_S"] for r in rr))
    for r in righe:
        _p(r, fam)
    q = benjamini_hochberg([r["p"] for r in righe]) if righe else []
    for r, qq in zip(righe, q):
        r["q"] = qq
        r["rapporto"] = r["omega"] / max(mediana[r["sezione"]], 1e-9)
        r["segnalata"] = bool(qq < soglia_q and r["N"] >= min_n)
    profilo = []
    for k, v in per_sez.items():
        rr = [r for r in righe if r["sezione"] == k]
        sN = sum(r["siti_N"] for r in rr); sS = sum(r["siti_S"] for r in rr)
        dN = sum(r["N"] for r in rr) / max(sN, 1); dS = sum(r["S"] for r in rr) / max(sS, 1)
        profilo.append({"sezione": k, "documenti": len(rr), "siti_N": sN, "siti_S": sS, "dN": dN, "dS": dS,
                        "omega": dN / dS if dS else float("inf"), "omega_mediano": mediana[k]})
    profilo.sort(key=lambda x: x["omega"])
    return {"righe": righe, "profilo": profilo, "segnalate": [r for r in righe if r["segnalata"]],
            "siti_conservati": len(consenso), "consenso": consenso, "famiglia": fam}


def parenti_piu_vicini(M) -> dict[str, str]:
    """Il documento con cui ciascuno condivide più blocchi copiati (il «parente» del confronto)."""
    from .sintenia_testi import vicini
    out = {}
    for t in M.taxa:
        if t.startswith("["):
            continue
        v = vicini(M, t, 1)
        if v and v[0][1] > 0:
            out[t] = v[0][0]
    return out


# ---------------------------------------------------------------- banco di mutazioni
_OPPOSTO = {"OBBLIGO": "può", "FACOLTA": "deve", "MINIMO": "massimo", "MASSIMO": "minimo", "TERMINE": "oltre",
            "AMMESSO": "escluso", "ESCLUSIONE": "ammesso", "SOLO": "anche", "TUTTI": "alcuni", "NEGAZIONE": ""}


def _altera_n(tok: str) -> str:
    if tok[0].isdigit():
        v = re.sub(r"[^\d]", "", tok) or "1"
        return str(int(v) * 3 + 1)
    return _OPPOSTO.get(_CLASSE_N.get(tok, ""), "non " + tok)


def banco(testi: dict[str, str], scheletri: dict, prove: int = 80, quante=(1, 2, 3), seme: int = 7, **kw) -> dict:
    """Mutazioni dirette ai siti conservati di una sezione: «N» cambia un obbligo che la famiglia tiene fermo
    (una soglia, un «deve» che diventa «può», un «almeno» che diventa «massimo»), «S» cambia parole che la famiglia
    tiene ferme senza toccare gli obblighi. Ricordo: la sezione mutata con N viene segnalata; falsi allarmi: la
    sezione mutata con S viene segnalata, o un'altra sezione dello stesso documento lo è."""
    import random
    rng = random.Random(seme)
    base = analizza(testi, scheletri, **kw)
    cons = base["consenso"]
    vocab = [w for w in {t for t, c in _classi(" ".join(list(testi.values())[:3])) if c == "S" and len(t) > 4}]
    cand = []
    for r in base["righe"]:
        if r["segnalata"]:
            continue
        d, k = r["documento"], r["sezione"]
        cand.append((d, k))
    rng.shuffle(cand)
    esiti = []
    i = 0
    for d, k in cand:
        if len(esiti) >= prove:
            break
        sk = scheletri[d]
        s = next((x for x in sk.sezioni if x.omologo == k), None)
        if s is None:
            continue
        sezione = testi[d][s.inizio:s.fine]
        tipo = "N" if i % 2 == 0 else "S"
        n_mut = quante[(i // 2) % len(quante)]
        siti = [x for x in _siti(_classi(sezione, True), True) if (k, x[0], x[1]) in cons and cons[(k, x[0], x[1])] == x[2]
                and x[1] == tipo]
        if len(siti) < n_mut:
            continue
        i += 1
        scelti = sorted(rng.sample(siti, n_mut), key=lambda x: -x[3])
        nuovo = sezione
        for ctx, c, v, a, b in scelti:
            orig = nuovo[a:b]
            nuovo = nuovo[:a] + (_altera_n(orig.lower()) if tipo == "N" else rng.choice(vocab)) + nuovo[b:]
        delta = len(nuovo) - len(sezione)
        t2 = testi[d][:s.inizio] + nuovo + testi[d][s.fine:]
        sk2 = copy.deepcopy(sk)
        for x in sk2.sezioni:
            if x.inizio > s.inizio:
                x.inizio += delta
            if x.fine is not None and x.fine >= s.fine:
                x.fine += delta
        siti_d = {kk: _siti(_classi(pulisci(tt))) for kk, tt in testo_sezioni(t2, sk2).items()}
        mie = _righe_documento(d, siti_d, cons)
        for x in mie:
            b0 = next((y for y in base["righe"] if y["documento"] == d and y["sezione"] == x["sezione"]), None)
            N, sN, S, sS = base["famiglia"][x["sezione"]]
            if b0:                                       # famiglia senza il documento (com'era prima della mutazione)
                N, sN, S, sS = N - b0["N"], sN - b0["siti_N"], S - b0["S"], sS - b0["siti_S"]
            _p(x, {x["sezione"]: (N, sN, S, sS)}, fuori=False)
        altri = [x for x in base["righe"] if x["documento"] != d]
        tutte = altri + mie
        qq = benjamini_hochberg([x["p"] for x in tutte])
        for x, qv in zip(tutte, qq):
            if x["documento"] == d:
                x["q"] = qv
                x["segnalata"] = bool(qv < kw.get("soglia_q", 0.05) and x["N"] >= kw.get("min_n", 2))
        ordine = sorted(tutte, key=lambda x: x["p"])
        r = {"righe": tutte}
        pos = next((j for j, x in enumerate(ordine, 1) if x["documento"] == d and x["sezione"] == k), None)
        riga = next((x for x in mie if x["sezione"] == k), {})
        prima = next((x for x in base["righe"] if x["documento"] == d and x["sezione"] == k), {})
        esiti.append({"tipo": tipo, "mutazioni": n_mut, "documento": d, "sezione": k,
                      "N_prima": prima.get("N"), "N_dopo": riga.get("N"), "p": riga.get("p"), "posizione": pos,
                      "su": len(ordine), "prima_nel_documento": bool(mie and min(mie, key=lambda x: x["p"])["sezione"] == k
                                                                     and riga.get("p", 1) < 0.05),
                      "segnalata": any(x["segnalata"] and x["sezione"] == k for x in mie),
                      "altre": sum(1 for x in mie if x["segnalata"] and x["sezione"] != k)})
    riassunto = {}
    for tipo in ("N", "S"):
        for n in quante:
            e = [x for x in esiti if x["tipo"] == tipo and x["mutazioni"] == n]
            if e:
                riassunto[f"{tipo}{n}"] = {"prove": len(e), "segnalata": sum(x["segnalata"] for x in e) / len(e),
                                           "prima_nel_documento": sum(x["prima_nel_documento"] for x in e) / len(e),
                                           "nel_primo_1%": sum(1 for x in e if x["posizione"] and x["posizione"] <= max(1, x["su"] // 100)) / len(e),
                                           "altre_sezioni": sum(x["altre"] for x in e)}
    return {"riassunto": riassunto, "esiti": esiti, "segnalate_di_base": len(base["segnalate"])}


# ---------------------------------------------------------------- uscite
def sintesi(r: dict, quante: int = 15) -> dict:
    """Ciò che serve all'interfaccia e al report: profilo per sezione e classifica degli scostamenti."""
    righe = sorted((x for x in r["righe"] if x["N"] > 0), key=lambda x: x["p"])[:quante]
    return {"profilo": [{k: (None if isinstance(v, float) and not math.isfinite(v) else v) for k, v in p.items()} for p in r["profilo"]],
            "classifica": [{k: x[k] for k in ("documento", "sezione", "N", "siti_N", "S", "siti_S", "atteso_N", "p", "q", "segnalata", "esempi")}
                           for x in righe],
            "segnalate": len(r["segnalate"]), "siti_conservati": r["siti_conservati"], "righe": len(r["righe"])}


def svg_profilo(profilo: list[dict], larghezza: int = 760) -> str:
    """ω per sezione su scala logaritmica, con la linea della neutralità (ω = 1)."""
    import html as _h
    v = [p for p in profilo if p.get("omega") is not None and p["siti_N"] > 0]
    if not v:
        return ""
    H, top, sx = 18, 26, 190
    lo, hi = -2.0, 1.0                                   # log10 ω da 0.01 a 10
    X = lambda w: sx + (min(max(math.log10(max(w, 0.01)), lo), hi) - lo) / (hi - lo) * (larghezza - sx - 20)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {larghezza} {top + len(v) * H + 30}" font-family="IBM Plex Mono,Menlo,monospace">']
    for t in (0.01, 0.1, 1, 10):
        out.append(f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="{top - 6}" y2="{top + len(v) * H}" stroke="{"#ffb547" if t == 1 else "#26353d"}" stroke-dasharray="{"4 3" if t == 1 else ""}"/>'
                   f'<text x="{X(t):.1f}" y="{top - 10}" font-size="10" fill="#7d929c" text-anchor="middle">{t:g}</text>')
    for i, p in enumerate(v):
        y = top + i * H
        w = p["omega"]
        c = "#4fd1e0" if w < 1 else "#ff7a70"
        out.append(f'<text x="{sx - 8}" y="{y + 12}" font-size="11" fill="#c9d7dc" text-anchor="end">{_h.escape(p["sezione"])}</text>')
        out.append(f'<rect x="{X(0.01):.1f}" y="{y + 3}" width="{max(X(w) - X(0.01), 1):.1f}" height="11" rx="2" fill="{c}" opacity=".85">'
                   f'<title>ω = {w:.2f} · dN {p["dN"]:.4f} su {p["siti_N"]} siti · dS {p["dS"]:.4f} su {p["siti_S"]} siti · {p["documenti"]} documenti</title></rect>')
    out.append(f'<text x="{sx}" y="{top + len(v) * H + 20}" font-size="10.5" fill="#7d929c">ω = dN/dS sui siti conservati della famiglia · sotto 1 (azzurro) la sezione è copiata fedelmente, sopra 1 (rosso) cambiano più gli obblighi delle parole</text>')
    out.append("</svg>")
    return "".join(out)


def tabella(classifica: list[dict], codice=lambda x: x) -> str:
    import html as _h
    righe = []
    for x in classifica:
        es = "<br>".join(f"«…{_h.escape(e['contesto'])}» famiglia: <b>{_h.escape(e['famiglia'])}</b> → documento: <b style='color:#ff7a70'>{_h.escape(e['documento'])}</b>"
                         for e in x["esempi"][:3])
        righe.append(f"<tr><td>{_h.escape(codice(x['documento']))}</td><td>{_h.escape(x['sezione'])}</td><td>{x['N']} su {x['siti_N']} (attesi {x['atteso_N']:.2f})</td>"
                     f"<td>{x['p']:.1e}</td><td>{x['q']:.2f}{' ●' if x['segnalata'] else ''}</td><td style='font-size:12px'>{es}</td></tr>")
    return ("<table><tr><th>Documento</th><th>Sezione</th><th>Obblighi cambiati nei siti conservati</th><th>p</th><th>q (BH)</th><th>Dove</th></tr>"
            + "".join(righe) + "</table>")
