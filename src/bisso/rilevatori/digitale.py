"""Digitale, cybersicurezza e IA: i riferimenti che contano per RTD, CISO / referente per la cybersicurezza e
referente IA.

Quattro controlli, tutti sul catalogo dichiarato in dati/atti_digitale.json (ogni voce con la sua fonte):
1. determinazioni ACN e AgID citate quando erano già state sostituite (o citate come bozze dopo l'adozione);
2. Piano triennale per l'informatica: edizione o aggiornamento superati alla data del documento;
3. scadenze annuali (dichiarazione di accessibilità 23 settembre, obiettivi di accessibilità 31 marzo);
4. termini di notifica degli incidenti (24 ore, 72 ore, un mese) e degli interventi risolutivi (15 giorni).

La data del documento è la più recente che vi compare: un atto storico che cita una determinazione allora vigente
non genera rilievi. Ogni rilievo dice a quale ruolo interessa e resta «da verificare» se la fonte del catalogo
non è il sito dell'autorità.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from ..modello import Citazione, Rilievo
from ._testo import MESI, date_in, esatto, frase

_KB = json.loads((Path(__file__).parent.parent / "dati" / "atti_digitale.json").read_text(encoding="utf-8"))
RUOLI = {"ciso": "CISO / referente cybersicurezza", "rtd": "RTD", "ia": "referente IA"}

_DET = re.compile(r"determin(?:azione|a)\b(?:[^.\n;]{0,70}?)\bn(?:\.|um(?:ero)?\.?)?\s*°?\s*(\d{2,6})"
                  r"(?:\s*/\s*(\d{4})|[^.\n;]{0,12}?\bdel\s+(?:\d{1,2}°?\s+(?:" + "|".join(MESI) + r")\s+|\d{1,2}[./]\d{1,2}[./])(\d{4}))?",
                  re.I)
_ACN = re.compile(r"\bACN\b|cybersicurezza nazionale|cibersicurezza nazionale", re.I)
_AGID = re.compile(r"\bAG[Ii][Dd]\b|Italia digitale", re.I)
_PT = re.compile(r"piano\s+triennale\s+per\s+l['’]\s*informatica(?:\s+(?:nella|della)\s+(?:pubblica\s+amministrazione|p\.?\s?a\.?))?"
                 r"[\s,(–-]*(?:edizione\s+)?(20\d{2})\s*[-–/]\s*(20\d{2})(?:[^.\n]{0,30}?aggiornamento\s+(20\d{2}))?", re.I)
_PT_CONTESTO = re.compile(r"informatica|\bICT\b|AgID|transizione (al )?digitale", re.I)
_ENTRO_GIORNO = re.compile(r"entro\s+(?:e\s+non\s+oltre\s+)?(?:il\s+)?(\d{1,2})°?\s+(" + "|".join(MESI) + r")\b", re.I)
_PAROLE_N = {"ventiquattro": 24, "quarantotto": 48, "settantadue": 72, "quindici": 15, "trenta": 30, "un": 1, "uno": 1}
_ORE = re.compile(r"(?:entro|non\s+oltre)\s+(?:le\s+|il\s+termine\s+(?:massimo\s+)?di\s+|(?:i|le)\s+successiv[ei]\s+)?"
                  r"(\d{1,3}|ventiquattro|quarantotto|settantadue)\s*(?:ore|h)\b", re.I)
_GIORNI = re.compile(r"(?:entro|non\s+oltre)\s+(?:il\s+termine\s+(?:massimo\s+)?di\s+)?(\d{1,3}|quindici|trenta|un|uno)\s+"
                     r"(giorn[oi]|mes[ei])\b", re.I)
_GDPR = re.compile(r"Garante|GDPR|2016/679|dati personali|art(?:\.|icolo)\s*33", re.I)
_INCIDENTE = re.compile(r"incident", re.I)
_PUBBLICA = re.compile(r"pubblic|aggiorn|present|compil|trasmett|comunic|rend\w+ pubblic", re.I)


def _oggi() -> date:
    return date.today()


_SCADENZA = re.compile(r"(entro|scadenz\w*|termine|fino\s+al|target|previst\w*|dal|al|entro il|a partire)\W*(il|l['’]|al)?\W*$", re.I)


_FIRMA = re.compile(r"Data:\s*(\d{2})/(\d{2})/(\d{4})\s+\d{2}:\d{2}:\d{2}")


def data_documento(d) -> date | None:
    """Data dell'atto, in quest'ordine:
    1. la marca temporale della firma digitale stampata nel PDF («Data: 16/10/2026 19:54:46»): la più recente;
    2. la data che si ripete in testata o a piè di pagina (almeno tre volte, più di ogni altra);
    3. altrimenti la più recente tra le date che non sono scadenze o termini («entro il…», «fino al…») e non cadono nel futuro.
    Un cronoprogramma pieno di date successive non sposta così la data di un rapporto."""
    testo = "\n".join(d.pagine)
    firme = []
    for m in _FIRMA.finditer(testo):
        try:
            firme.append(date(int(m.group(3)), int(m.group(2)), int(m.group(1))))
        except ValueError:
            pass
    if firme:
        return max(firme)
    lim = _oggi()
    tutte, conta = [], {}
    for p in d.pagine:
        for x, a, b, _ in date_in(p):
            if x.year < 1990 or x > lim:
                continue
            conta[x] = conta.get(x, 0) + 1
            if not _SCADENZA.search(p[max(0, a - 22):a]):
                tutte.append(x)
    ultima = max(tutte) if tutte else None
    if ultima:                            # la data di testata: ripetuta, e vicina all'ultima (non una legge del 2005)
        vicine = {x: n for x, n in conta.items() if 0 <= (ultima - x).days <= 365}
        if vicine:
            prima, n = max(vicine.items(), key=lambda kv: (kv[1], kv[0]))
            secondo = sorted(vicine.values(), reverse=True)[1] if len(vicine) > 1 else 0
            if n >= 3 and n > secondo:
                return prima
    return ultima


def _ruoli(v) -> str:
    return ", ".join(RUOLI.get(r, r) for r in v.get("ruoli", []))


def _certezza(v) -> str:
    return "alta" if v.get("verificato") else "da verificare"


def _cita(k, p, a, b, larga=True):
    if larga:
        s, e = frase(p, a, massimo=220)
        return Citazione(k, esatto(p, s, e).strip(" .;"))
    return Citazione(k, esatto(p, max(0, a - 30), min(len(p), b + 30)))


def _num(x: str) -> int:
    return _PAROLE_N.get(x.lower(), None) or int(x)


def _autorita(p: str, a: int, b: int, numero: str) -> str | None:
    intorno = p[max(0, a - 140):min(len(p), b + 140)]
    acn, agid = _ACN.search(intorno), _AGID.search(intorno)
    if acn and not agid:
        return "acn"
    if agid and not acn:
        return "agid"
    if acn and agid:     # la più vicina al numero
        pa, pg = abs(acn.start() - (a - max(0, a - 140))), abs(agid.start() - (a - max(0, a - 140)))
        return "acn" if pa <= pg else "agid"
    return "acn" if len(numero) == 6 else None


def _voce(aut: str, num: str, anno: str | None):
    det = _KB["determinazioni"]
    if anno:
        k = f"{aut}:{int(num)}/{anno}"
        return (k, det[k]) if k in det else (k, None)
    cand = [(k, v) for k, v in det.items() if k.startswith(f"{aut}:{int(num)}/")]
    return cand[0] if len(cand) == 1 else (f"{aut}:{int(num)}", None)


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    out: list[Rilievo] = []
    det = _KB["determinazioni"]

    def nuovo(**kw):
        out.append(Rilievo(id=f"DG{len(out) + 1}", origine="rilevatore:digitale", **kw))

    eta = (_oggi() - date.fromisoformat(_KB["aggiornato_al"])).days
    if eta > 180 and fonti is not None:
        fonti.registra("atti_digitale", "catalogo", f"aggiornato al {_KB['aggiornato_al']} ({eta} giorni fa)", "non consultata",
                       dettaglio="le determinazioni ACN e AgID cambiano spesso: aggiornare dati/atti_digitale.json")
    for k, d in docs.items():
        quando = data_documento(d) or _oggi()
        visti = set()
        for ip, p in enumerate(d.pagine, 1):
            # ------------------------------------------------ 1. determinazioni ACN e AgID
            for m in _DET.finditer(p):
                num, anno = m.group(1), m.group(2) or m.group(3)
                aut = _autorita(p, m.start(), m.end(), num)
                if not aut:
                    continue
                chiave, v = _voce(aut, num, anno)
                if (chiave, ip) in visti:
                    continue
                visti.add((chiave, ip))
                if v is None:
                    fonti and fonti.registra("atti_digitale", chiave, "determinazione non presente nel catalogo", "non trovato", k)
                    continue
                sost, dal = v.get("sostituita_da"), v.get("dal")
                if sost and dal and quando >= date.fromisoformat(dal):
                    nv = det.get(sost, {})
                    fonti and fonti.registra("atti_digitale", chiave, f"sostituita da {sost} dal {dal}", "difforme", k,
                                             v.get("fonte", ""), dettaglio=f"data del documento {quando:%d/%m/%Y}")
                    bozza = "una bozza in consultazione, " if v.get("bozza") else ""
                    nuovo(tipo="citazionale", gravita="media" if not v.get("bozza") else "alta", certezza=_certezza(v),
                          titolo=f"{k}: determinazione {v['autorita']} {chiave.split(':')[1]} superata ({_ruoli(v)})",
                          spiegazione=f"«{v['oggetto']}» è {bozza}sostituita da {nv.get('autorita', v['autorita'])} "
                                      f"{sost.split(':')[1]} dal {date.fromisoformat(dal):%d/%m/%Y} "
                                      f"({nv.get('oggetto', 'atto successivo')}). Il documento è del {quando:%d/%m/%Y}: "
                                      f"va citato l'atto vigente. Fonte del catalogo: {v.get('fonte', '')}",
                          citazioni=[_cita(k, p, m.start(), m.end())])
                elif v.get("bozza"):
                    s, e = frase(p, m.start(), massimo=300)
                    normativo = re.search(r"ai sensi|in conformità|previst\w* dall|secondo (le|quanto)|come (previsto|stabilito)",
                                          p[s:e], re.I)
                    fonti and fonti.registra("atti_digitale", chiave, "bozza in consultazione", "difforme" if normativo else "conforme", k,
                                             v.get("fonte", ""))
                    if normativo:
                        nuovo(tipo="citazionale", gravita="media", certezza=_certezza(v),
                              titolo=f"{k}: {chiave.split(':')[1]} è una consultazione, non linee guida adottate ({_ruoli(v)})",
                              spiegazione=f"«{v['oggetto']}»: alla data del catalogo ({_KB['aggiornato_al']}) non risulta "
                                          "l'adozione definitiva. Citarla come norma da rispettare è prematuro.",
                              citazioni=[_cita(k, p, m.start(), m.end())])
                else:
                    stato = "conforme"
                    vig = v.get("in_vigore_dal")
                    if vig and quando < date.fromisoformat(vig):
                        stato = "difforme"
                    fonti and fonti.registra("atti_digitale", chiave, v["oggetto"], stato, k, v.get("fonte", ""),
                                             dettaglio=f"ruoli: {_ruoli(v)}")
            # ------------------------------------------------ 1b. linee guida IA citate come bozza dopo l'adozione
            for m in re.finditer(r"(bozza|consultazione)[^.\n]{0,80}?linee\s+guida[^.\n]{0,60}?(intelligenza artificiale|\bIA\b)"
                                 r"|linee\s+guida[^.\n]{0,60}?(intelligenza artificiale|\bIA\b)[^.\n]{0,60}?(bozza|in consultazione)",
                                 p, re.I):
                adot = det["agid:169/2026"]
                if quando >= date.fromisoformat(adot["in_vigore_dal"]) and not re.search(r"sviluppo|procurement|acquisto",
                                                                                         m.group(0), re.I):
                    nuovo(tipo="citazionale", gravita="media", certezza="alta",
                          titolo=f"{k}: le Linee guida AgID sull'adozione dell'IA nella PA non sono più una bozza (referente IA, RTD)",
                          spiegazione=f"AgID le ha adottate con la determinazione n. 169 del 9 novembre 2026; il documento è "
                                      f"del {quando:%d/%m/%Y}. Fonte: {adot['fonte']}",
                          citazioni=[_cita(k, p, m.start(), m.end())])
            # ------------------------------------------------ 2. Piano triennale
            pt = _KB["piano_triennale"]
            for m in _PT.finditer(p):
                a0, a1, agg = int(m.group(1)), int(m.group(2)), m.group(3)
                v0, v1 = pt["edizione_vigente"]
                approvata = date.fromisoformat(pt["approvata"])
                intorno = p[max(0, m.start() - 90):m.end() + 60]
                storico = re.search(r"stato di attuazione|attuazione del|consuntiv|rendicont|precedente|previgente|"
                                    r"già previst|\.{5,}|nel (corso del )?20\d{2}", intorno, re.I)
                if a0 < v0 and quando >= approvata and storico:
                    fonti and fonti.registra("atti_digitale", f"Piano triennale {a0}-{a1}", "edizione precedente, richiamo storico",
                                             "conforme", k, pt["fonte"])
                elif a0 < v0 and quando >= approvata:
                    fonti and fonti.registra("atti_digitale", f"Piano triennale {a0}-{a1}", "edizione superata", "difforme", k,
                                             pt["fonte"])
                    nuovo(tipo="citazionale", gravita="media", certezza="da verificare",
                          titolo=f"{k}: Piano triennale {a0}-{a1} superato (RTD)",
                          spiegazione=f"Alla data del documento ({quando:%d/%m/%Y}) è vigente l'edizione {v0}-{v1}. "
                                      f"{pt['nota']} Se il richiamo è storico il rilievo non si applica.",
                          citazioni=[_cita(k, p, m.start(), m.end())])
                elif (a0, a1) == (v0, v1) and agg:
                    piu_recente = max((a for a, dd in pt["disponibile_dal"].items() if quando >= date.fromisoformat(dd)),
                                      default=None)
                    if piu_recente and int(agg) < int(piu_recente):
                        fonti and fonti.registra("atti_digitale", f"Piano triennale {a0}-{a1}, aggiornamento {agg}",
                                                 f"disponibile l'aggiornamento {piu_recente}", "difforme", k, pt["fonte"])
                        nuovo(tipo="citazionale", gravita="bassa", certezza="alta",
                              titolo=f"{k}: Piano triennale, aggiornamento {agg} superato dall'aggiornamento {piu_recente} (RTD)",
                              spiegazione=f"{pt['nota']} Il documento è del {quando:%d/%m/%Y}.",
                              citazioni=[_cita(k, p, m.start(), m.end())])
                    else:
                        fonti and fonti.registra("atti_digitale", f"Piano triennale {a0}-{a1}, aggiornamento {agg}", "vigente",
                                                 "conforme", k, pt["fonte"])
                elif (a0, a1) == (v0, v1):
                    fonti and fonti.registra("atti_digitale", f"Piano triennale {a0}-{a1}", "edizione vigente", "conforme", k,
                                             pt["fonte"])
                elif a0 > v1 - 1:
                    fonti and fonti.registra("atti_digitale", f"Piano triennale {a0}-{a1}",
                                             f"edizione non ancora approvata al {_KB['aggiornato_al']}", "non trovato", k, pt["fonte"])
            # ------------------------------------------------ 3. scadenze annuali
            for sc in _KB["scadenze"]:
                for m in re.finditer(sc["parole"], p, re.I):
                    s, e = frase(p, m.start(), massimo=400)
                    if not _PUBBLICA.search(p[s:e]):
                        continue
                    t = _ENTRO_GIORNO.search(p, m.end(), e)
                    if not t:
                        continue
                    g, me = int(t.group(1)), MESI[t.group(2).lower()]
                    giusto = (g, me) == (sc["giorno"], sc["mese"])
                    fonti and fonti.registra("atti_digitale", sc["id"], f"entro il {g} {t.group(2)}", "conforme" if giusto else "difforme",
                                             k, sc["fonte"])
                    if not giusto:
                        nuovo(tipo="numerica", gravita="media", certezza=_certezza(sc),
                              titolo=f"{k}: scadenza «entro il {g} {t.group(2)}» diversa da quella di legge ({_ruoli(sc)})",
                              spiegazione=f"Per norma {sc['descrizione']}. Se è una scadenza interna anticipata, va detto.",
                              citazioni=[_cita(k, p, m.start(), t.end())])
            # ------------------------------------------------ 4. termini di notifica
            chiavi = [(re.compile(t["parole"], re.I), t) for t in _KB["termini_orari"]]
            for m in _ORE.finditer(p):
                s, e = frase(p, m.start(), massimo=500)
                if not _INCIDENTE.search(p[max(0, s - 300):e]) or _GDPR.search(p[s:e]):
                    continue
                prima = p[max(s, m.start() - 90):m.start()]
                migliore = None
                for rx, t in chiavi:
                    for km in rx.finditer(prima):
                        if migliore is None or km.end() > migliore[0]:
                            migliore = (km.end(), t)
                if not migliore:
                    continue
                t, ore = migliore[1], _num(m.group(1))
                giusto = ore == t["ore"]
                fonti and fonti.registra("atti_digitale", t["id"], f"{ore} ore", "conforme" if giusto else "difforme", k, t["fonte"])
                if not giusto:
                    nuovo(tipo="numerica", gravita="alta", certezza=_certezza(t),
                          titolo=f"{k}: termine di {ore} ore per la {t['id'].replace('_', ' ')} diverso da {t['ore']} ore ({_ruoli(t)})",
                          spiegazione=f"Per norma: {t['descrizione']}. Un termine diverso in una procedura interna espone "
                                      "l'ente a una notifica tardiva.",
                          citazioni=[_cita(k, p, m.start(), m.end())])
            for t in _KB["termini_giorni"]:
                for km in re.finditer(t["parole"], p, re.I):
                    s, e = frase(p, km.start(), massimo=400)
                    g = _GIORNI.search(p, km.end(), min(e, km.end() + 120))
                    if not g:
                        continue
                    n, u = _num(g.group(1)), g.group(2).lower()
                    giorni = n * 30 if u.startswith("mes") else n
                    giusto = giorni == t["giorni"]
                    fonti and fonti.registra("atti_digitale", t["id"], g.group(0), "conforme" if giusto else "difforme", k, t["fonte"])
                    if not giusto:
                        nuovo(tipo="numerica", gravita="media", certezza=_certezza(t),
                              titolo=f"{k}: «{g.group(0)}» per {t['parole']} diverso dal termine di legge ({_ruoli(t)})",
                              spiegazione=f"Per norma: {t['descrizione']}.",
                              citazioni=[_cita(k, p, km.start(), g.end())])
    return out
