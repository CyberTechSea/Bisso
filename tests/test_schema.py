"""Confronto di un documento con il suo schema: titoli gerarchici, esiti, fonti, corrispondenze, sintenia."""
import json

from bisso import schema as sc

_REL = """RELAZIONE

INDICE
1. PREMESSA ........................ 2

1. PREMESSA
Il contratto chiede di verificare la presenza della prateria.
   1. Verifica in situ: elenco degli obiettivi.

2. MATERIALI E METODI
2.1 AREA DI STUDIO
Tre sub-aree.
2.2 ANALISI FENOLOGICHE
Metodo.
2.4 ANALISI DELLA BIOMASSA
Metodo.

3. RISULTATI
3.1 Analisi fenologiche
Valori.
3.2 Analisi della biomassa
Valori. La torbidità non è stata misurata.
3.2 Visual census
Specie.

4. CONCLUSIONI
Misure di compensazione proposte.
"""

_SCHEMA = {"titolo": "prova", "natura": "contrattuale",
           "parti": {"metodi": "METODI", "risultati": "RISULTATI", "conclusioni": "CONCLUSIONI"},
           "corrispondenze": [["metodi", "risultati"]],
           "elementi": [
               {"chiave": "f", "titolo": "Fenologia", "cerca": "FENOLOGIC", "in": ["metodi", "risultati"],
                "fonte": {"doc": "contratto", "testo": "analisi   fenologiche"}},
               {"chiave": "t", "titolo": "Torbidità", "cerca": "torbidit", "in": ["risultati"]},
               {"chiave": "l", "titolo": "Lepidocronologia", "cerca": "LEPIDOCRON", "fonte": {"doc": "contratto", "testo": "non c'è"}},
               {"chiave": "c", "titolo": "Compensazione", "cerca": "COMPENSA|compensa", "in": ["conclusioni"]}]}


def _doc(t, id="rel"):
    d = sc.Documento(id, t, sc.titoli_da_testo(t))
    d.anomalie = sc.numerazione(d.titoli)
    return d


def test_titoli_gerarchici_e_numerazione():
    d = _doc(_REL)
    nums = [t.numero for t in d.titoli]
    assert nums == ["1", "2", "2.1", "2.2", "2.4", "3", "3.1", "3.2", "3.2", "4"]
    tipi = {(a["tipo"], a["titolo"].split()[0]) for a in d.anomalie}
    assert ("salto di numerazione", "2.4") in tipi and ("numero ripetuto", "3.2") in tipi


def test_esiti_e_fonti():
    r = sc.confronta(_doc(_REL), _SCHEMA, {"contratto": "Si chiedono le analisi fenologiche e altro."})
    e = {x["chiave"]: x for x in r["righe"]}
    assert e["f"]["esito"] == "titolo" and e["f"]["fonte_verificata"] is True
    assert e["t"]["esito"] == "solo nel testo" and "torbidità" in e["t"]["esiti"][0]["citazione"]
    assert e["l"]["esito"] == "assente" and e["l"]["fonte_verificata"] is False
    assert e["c"]["esito"] == "solo nel testo"
    senza = r["corrispondenze"][0]["senza_riscontro"]
    assert any(c["metodi"] and "AREA" in c["metodi"] for c in senza)
    assert any(c["risultati"] and "Visual" in c["risultati"] for c in senza)
    json.dumps(r)


def test_sintenia_rinominata_e_aggiunta():
    vecchio = _doc(_REL.replace("4. CONCLUSIONI", "4. DISCUSSIONE"), "v")
    nuovo = _doc(_REL + "\n5. BIBLIOGRAFIA\nAutori.\n", "n")
    s = sc.sintenia(nuovo, vecchio)
    stati = {(z["vecchio"], z["nuovo"]): z["stato"] for z in s["sezioni"]}
    assert stati[("4 DISCUSSIONE", "4 CONCLUSIONI")] == "rinominata"
    assert stati[(None, "5 BIBLIOGRAFIA")] == "aggiunta"


def test_pagina():
    r = sc.confronta(_doc(_REL), _SCHEMA)
    h = sc.pagina(r, sc.sintenia(_doc(_REL), _doc(_REL, "v")))
    assert "confronto con lo schema" in h and "</script>" in h
