"""Rete median-joining, linkage disequilibrium, codici delle foglie, scheletro dei PIAO."""
import numpy as np

from bisso import otu, rete
from bisso.modelli_piao import MODELLI_PIAO, titoli_piao
from bisso.scheletro import estrai


def test_mj_recupera_il_mediano_mancante():
    # tre sequenze a stella attorno a un antenato non osservato 000000: il mediano deve comparire
    X = np.array([[1, 1, 0, 0, 0, 0], [0, 0, 1, 1, 0, 0], [0, 0, 0, 0, 1, 1]], np.int8)
    r = rete.median_joining(X, np.ones(6))
    assert r["osservati"] == 3 and r["mediani"] == 1
    assert r["lunghezza"] == 6 and len(r["archi"]) == 3


def test_mj_catena_senza_mediani():
    X = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [1, 1, 1]], np.int8)
    r = rete.median_joining(X, np.ones(3))
    assert r["mediani"] == 0 and r["lunghezza"] == 3


def test_mj_raggruppa_identici():
    X = np.array([[0, 1], [0, 1], [1, 1]], np.int8)
    r = rete.median_joining(X, np.ones(2))
    assert r["osservati"] == 2 and sorted(map(len, r["membri"])) == [1, 2]


def test_ld_quattro_gameti_e_r2():
    X = np.array([[0, 0, 0], [1, 1, 0], [0, 0, 1], [1, 1, 1]], np.int8)
    r = rete.ld(X)
    R = np.array(r["r2"])
    assert R[0, 1] == 1.0                         # colonne identiche: associazione completa
    assert R[0, 2] == 0.0                         # indipendenti
    assert 0 < r["incompatibili"] < 1             # la coppia (0,2) ha tutte e quattro le combinazioni


def test_codici_uniformi():
    e = otu.etichette(["CNR_2024-2026", "CNR_2025-2027", "DIP_123_disc", "DIP_456_let", "[ANAC 1/2017]"])
    assert e["CNR_2024-2026"]["codice"] == "CNR-24" and e["CNR_2025-2027"]["codice"] == "CNR-25"
    assert {e["DIP_123_disc"]["codice"], e["DIP_456_let"]["codice"]} == {"DIP01", "DIP02"}
    assert e["[ANAC 1/2017]"]["codice"] == "M17"
    assert e["CNR_2024-2026"]["colore"] == e["CNR_2025-2027"]["colore"] != e["DIP_123_disc"]["colore"]
    assert len({v["codice"] for v in e.values()}) == 5


PIAO = """PIANO INTEGRATO DI ATTIVITÀ E ORGANIZZAZIONE 2025-2027

INDICE
Sezione 1 – Scheda anagrafica ............ 3
Sezione 2 – Valore pubblico ............ 5

Premessa
Il piano comprende la scheda anagrafica, il valore pubblico e la performance.

SEZIONE 1 – SCHEDA ANAGRAFICA DELL'AMMINISTRAZIONE
testo testo testo
Testo uno.
Testo due.

SEZIONE 2 – VALORE PUBBLICO, PERFORMANCE E
ANTICORRUZIONE
Testo uno.
Testo due.
2.2      PERFORMANCE
Testo uno.
Testo due.
1. Obiettivo uno, che riporta
i risultati attesi
2.3 Rischi corruttivi e trasparenza
Testo uno.
Testo due.
SEZIONE 3 – ORGANIZZAZIONE E CAPITALE UMANO
Testo uno.
Testo due.
3.2 Organizzazione del lavoro agile
Testo uno.
Testo due.
3.3 Piano triennale dei fabbisogni di personale
Testo uno.
Testo due.
3.4 Formazione del personale
Testo uno.
Testo due.
SEZIONE 4 – MONITORAGGIO
Testo uno.
Testo due.
"""


def test_titoli_piao_fonde_e_scarta():
    t = [s for _, s in titoli_piao(PIAO.splitlines())]
    assert "SEZIONE 2 – VALORE PUBBLICO, PERFORMANCE E ANTICORRUZIONE" in t      # titolo a capo fuso
    assert not any("Obiettivo uno" in s for s in t)                             # voce di elenco
    assert not any("...." in s for s in t)                                      # sommario


def test_scheletro_piao():
    sk = estrai("X", PIAO, MODELLI_PIAO)
    assert [s.omologo for s in sk.sezioni] == ["anagrafica", "valore_pubblico", "performance", "rischi", "organizzazione",
                                                "lavoro_agile", "fabbisogni", "formazione", "monitoraggio"]
    assert not [a for a in sk.anomalie if a["tipo"] == "inversione d'ordine"]
