"""dN/dS delle clausole: classi dei token, siti conservati, test, banco di mutazioni."""
import random

from bisso import selezione as SE
from bisso.libreria import Sezioni
from bisso.scheletro import estrai

MOD = {"m": Sezioni([(k.lower(), k, k) for k in ("PREMESSE", "OGGETTO", "DURATA", "REQUISITI", "GARANZIE", "CHIARIMENTI")])}
FRASI = ["Il concorrente deve possedere un fatturato minimo pari a {f} euro negli ultimi tre esercizi.",
         "La garanzia provvisoria è pari al 2 per cento del prezzo base e deve essere costituita entro 10 giorni.",
         "Non è ammesso il subappalto delle prestazioni principali oltre il 40 per cento.",
         "Le richieste di chiarimento devono pervenire almeno 6 giorni prima della scadenza.",
         "Il contratto ha durata di {d} mesi e può essere rinnovato una sola volta."]


def _doc(i, fatt, durata, alterato=False):
    righe = []
    for n, s in enumerate(["PREMESSE", "OGGETTO", "DURATA", "REQUISITI", "GARANZIE", "CHIARIMENTI"], 1):
        righe.append(f"{n}. {s}")
        corpo = " ".join(FRASI).format(f=fatt, d=durata)
        if alterato and s == "REQUISITI":
            corpo = corpo.replace("almeno 6 giorni", "almeno 30 giorni").replace("Non è ammesso", "È ammesso").replace("deve possedere", "può possedere")
        righe.append(f"Testo della sezione {s.lower()} del documento numero {i}. " + corpo)
    return "\n".join(righe) + "\n"


def _corpus(alterato=None):
    rng = random.Random(1)
    testi = {f"D{i}": _doc(i, rng.choice([100000, 250000, 400000]), rng.choice([12, 24, 36]), alterato == i) for i in range(12)}
    return testi, {k: estrai(k, t, MOD) for k, t in testi.items()}


def test_classi():
    c = dict(SE._classi("Il 12/03/2021 nel 2020 il concorrente deve versare 500 euro ai sensi dell'art. 83 comma 3, CIG 8141456E04, punto 14.1"))
    assert c["deve"] == "N" and c["500"] == "N" and c["concorrente"] == "S"
    assert c["2020"] == "neutra" and c["<data>"] == "neutra" and c["14.1"] == "neutra"
    assert c["83"] == "R" and c["3"] == "R"
    assert SE.canonico("dovrà", "N") == SE.canonico("deve", "N") != SE.canonico("può", "N")


def test_parametri_variabili_non_contano():
    testi, sks = _corpus()
    r = SE.analizza(testi, sks)
    # fatturato e durata variano fra i documenti: non sono siti conservati, quindi nessuno scostamento N
    assert all(x["N"] == 0 for x in r["righe"])
    assert not r["segnalate"]


def test_obblighi_cambiati_in_un_documento():
    testi, sks = _corpus(alterato=5)
    r = SE.analizza(testi, sks)
    top = min(r["righe"], key=lambda x: x["p"])
    assert (top["documento"], top["sezione"]) == ("D5", "requisiti")
    assert top["N"] >= 3 and top["segnalata"]
    assert {e["documento"] for e in top["esempi"]} & {"30", "FACOLTA"}


def test_fisher_e_poisson():
    assert SE.fisher_maggiore(0, 10, 0, 10) == 1.0
    assert SE.fisher_maggiore(5, 10, 0, 100) < 1e-4
    assert abs(SE.poisson_coda(1, 1.0) - (1 - 2.718281828 ** -1)) < 1e-6
    assert SE.benjamini_hochberg([0.01, 0.04, 0.03]) == [0.03, 0.04, 0.04]


def test_banco():
    testi, sks = _corpus()
    b = SE.banco(testi, sks, prove=12, quante=(3,))
    assert b["riassunto"]["S3"]["segnalata"] == 0.0           # parole cambiate: nessun allarme
    assert b["riassunto"]["N3"]["prima_nel_documento"] >= 0.5
