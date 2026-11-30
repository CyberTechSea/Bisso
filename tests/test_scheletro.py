"""Morfometria dello scheletro: estrazione, omologia, anomalie, Procrustes, TPS, filogenesi, console."""
import json

import numpy as np

from bisso import scheletro as sk
from bisso import trace

_TITOLI = [t for _, t, _ in sk.MODELLO_ANAC_2017]


def _disciplinare(salta=(), numeri=None, extra=None, corpo="Testo della sezione con obblighi e termini. ", rip=6,
                  frase_rara=""):
    righe, n = ["DISCIPLINARE DI GARA", "", "INDICE", "1. PREMESSE ............ 3", ""], 0
    for i, t in enumerate(_TITOLI):
        if i in salta:
            continue
        n += 1
        num = numeri[n - 1] if numeri else n
        righe += ["", f"{num}. {t.upper()}", "", (corpo * rip) + frase_rara, ""]
        if extra and i == extra[0]:
            n += 1
            righe += ["", f"{n}. {extra[1]}", "", corpo * 3, ""]
    return "\n".join(righe)


def test_estrae_sezioni_e_omologhi_ignorando_l_indice():
    s = sk.estrai("a", _disciplinare())
    assert len(s.sezioni) == len(_TITOLI)
    assert s.sezioni[0].titolo == "PREMESSE" and s.sezioni[0].inizio > 0
    assert len(s.presenti) == len(_TITOLI)
    assert [a for a in s.anomalie if a["tipo"] != "sezione senza omologo"] == []


def test_salto_di_numerazione_e_numero_ripetuto():
    num = list(range(1, 27))
    num[10:] = [x + 1 for x in num[10:]]           # dopo 10 viene 12
    num[20] = num[19]                                # doppione
    s = sk.estrai("b", _disciplinare(numeri=num))
    tipi = [a["tipo"] for a in s.anomalie]
    assert "salto di numerazione" in tipi and "numero ripetuto" in tipi
    salto = next(a for a in s.anomalie if a["tipo"] == "salto di numerazione")
    assert salto["mancano"] == [11]


def test_sezione_propria_e_omessa():
    s = sk.estrai("c", _disciplinare(salta=(10,), extra=(3, "PIATTAFORMA TELEMATICA")))
    assert "sopralluogo" not in s.presenti
    assert any(a["tipo"] == "sezione senza omologo" and "PIATTAFORMA" in a["titolo"] for a in s.anomalie)


def test_inversione_d_ordine():
    t = _disciplinare().replace("20. COMMISSIONE GIUDICATRICE", "20. XX").replace(
        "19. SVOLGIMENTO DELLE OPERAZIONI DI GARA: APERTURA DELLA BUSTA A", "19. COMMISSIONE GIUDICATRICE").replace(
        "20. XX", "20. SVOLGIMENTO DELLE OPERAZIONI DI GARA")
    s = sk.estrai("d", t)
    assert any(a["tipo"] == "inversione d'ordine" for a in s.anomalie)


def test_numerazione_implicita_riconosciuta_dai_titoli():
    t = "\n".join(f"\n{x.upper()}\n\nTesto della sezione.\n" for x in _TITOLI)
    s = sk.estrai("e", t)
    assert s.implicita and len(s.presenti) >= 20
    assert s.anomalie[0]["tipo"] == "numerazione implicita"


def test_cella_di_tabella_non_e_un_titolo():
    t = _disciplinare().replace("18. CRITERIO DI AGGIUDICAZIONE", "18. CRITERIO DI AGGIUDICAZIONE\n\nCONSULENTE CHE ILLUSTRI LE COPERTURE\n17     INERENTI L'APERTURA DEI SINISTRI")
    s = sk.estrai("f", t)
    assert not any("INERENTI" in x.titolo for x in s.sezioni)


def test_gpa_tps_e_morfospazio():
    testi = {f"d{i}": _disciplinare(rip=4 + i, salta=((5,) if i == 3 else ())) for i in range(5)}
    testi["lungo"] = _disciplinare(rip=4).replace("Testo della sezione con obblighi e termini. " * 4,
                                                  "Testo della sezione con obblighi e termini. " * 40, 3)
    r = sk.analizza(testi)
    assert r["pca"]["varianza"][0] > 0
    assert "req_generali" in r["documenti"]["d3"]["mancanti"]
    # il documento con tre sezioni gonfiate è il più lontano dal consenso
    dist = {k: d["distanza"] for k, d in r["documenti"].items()}
    assert max(dist, key=dist.get) == "lungo"
    assert r["documenti"]["lungo"]["energia"] > 0
    json.dumps(r, default=float)


def test_tps_identita_e_procrustes_invarianza():
    X = np.random.default_rng(1).random((8, 2))
    f, e = sk.tps(X, X)
    assert abs(e) < 1e-6 and np.allclose(f(X), X, atol=1e-6)
    al, M, _ = sk.gpa([X, X * 3 + 5, X + 0.1], rotazione=False)
    assert max(sk.distanza_procrustes(Y, M) for Y in al) < 1e-9


def test_filogenesi_raggruppa_le_copie():
    base = {f"x{i}": _disciplinare(frase_rara=f" clausola speciale numero {i} della stazione ") for i in range(3)}
    copia = "fornitura di azoto liquido con consegna settimanale presso il laboratorio di criogenia del dipartimento "
    base["a1"] = _disciplinare(frase_rara=" " + copia)
    base["a2"] = _disciplinare(frase_rara=" " + copia)
    base["x3"] = _disciplinare()
    f = sk.filogenesi(base)
    assert f["gemelli"][0][:2] in (["a1", "a2"], ["a2", "a1"])
    assert f["newick"].endswith(";")


def test_eventi_alla_console():
    visti = []
    togli = trace.ascolta(visti.append)
    try:
        sk.analizza({f"d{i}": _disciplinare(rip=3 + i) for i in range(4)})
    finally:
        togli()
    tipi = {e["tipo"] for e in visti}
    assert {"scheletro_doc", "scheletro_gpa", "scheletro_filogenesi"} <= tipi
    with trace.sospeso():
        n = len(visti)
        trace.evento("prova")
    assert len(visti) == n


def test_pagina_morfospazio():
    from bisso.morfospazio import pagina
    r = sk.analizza({f"d{i}": _disciplinare(rip=3 + i) for i in range(4)})
    h = pagina(r, "prova")
    assert "<svg id=\"albero\"" in h and "morfometria dello scheletro" in h and "</script>" in h


def test_banco_di_mutazioni():
    testi = {f"d{i}": _disciplinare(rip=3 + i) for i in range(3)}
    b = sk.banco(testi, n=3)
    assert b["ricordo"]["salto"]["quota"] == 1.0 and b["ricordo"]["doppione"]["quota"] == 1.0
    assert b["ricordo"]["omissione"]["iniettati"] > 0
    assert b["originali_con_anomalie"] == {}


def test_modello_emerso_dal_corpus():
    testi = {f"d{i}": _disciplinare(rip=3 + i, salta=((i,) if i < 3 else ())) for i in range(6)}
    r = sk.analizza(testi)
    em = r["modello_emerso"]["tutti"]
    assert len(em["righe"]) >= 24
    assert np.mean([x["purezza"] for x in em["righe"]]) > 0.75
    seq = {"a": ["PREMESSE", "OGGETTO", "DURATA"], "b": ["PREMESSE", "PIATTAFORMA TELEMATICA", "OGGETTO", "DURATA"],
           "c": ["PREMESSE", "OGGETTO DELL'APPALTO", "DURATA DEL CONTRATTO"]}
    ali = sk.allineamento_titoli(seq)
    cons = [c["titolo"] for c in ali["colonne"] if c["conservata"]]
    assert len(cons) == 3 and any("PIATTAFORMA" in c["titolo"] and not c["conservata"] for c in ali["colonne"])
