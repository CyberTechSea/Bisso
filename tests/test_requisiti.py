"""Rilevatore «requisiti»: testi sintetici modellati sulle clausole censurate da ANAC (delibere 284/2025, 408/2025)."""
from datetime import date
from bisso.rilevatori.requisiti import analizza_testo

TESTA = "DISCIPLINARE DI GARA\n\n5. REQUISITI DI ORDINE GENERALE\nTesto.\n\n6. REQUISITI DI ORDINE SPECIALE E MEZZI DI PROVA\n" \
        "I concorrenti devono possedere, a pena di esclusione, i requisiti previsti nei commi seguenti.\n\n"
CODA = "\n\n7. AVVALIMENTO\nIl concorrente può avvalersi di altri operatori.\n"
RIGHE = "\n".join(["Il requisito si dimostra con la documentazione prevista dal Codice e dal presente disciplinare."] * 5)

SBAGLIATO = TESTA + RIGHE + """
a) aver eseguito nell'ultimo triennio antecedente la pubblicazione almeno un servizio analogo di raccolta dei rifiuti urbani;
b) aver realizzato, negli esercizi relativi agli anni 2022-2023-2024, un fatturato specifico nel triennio non inferiore a euro 3.000.000;
c) essere in possesso del certificato UNI EN ISO 9001:2015 per i servizi di igiene urbana;
d) avere la disponibilità, già in fase di gara, di un cantiere-deposito ubicato nel territorio del Comune;
e) avere la disponibilità dei mezzi e delle attrezzature tecniche previste dal capitolato.
""" + CODA

GIUSTO = TESTA + RIGHE + """
a) aver eseguito negli ultimi dieci anni dalla data di indizione almeno un servizio analogo di raccolta dei rifiuti urbani;
b) aver realizzato un fatturato globale nei migliori tre degli ultimi cinque esercizi non inferiore a euro 3.000.000;
c) impegnarsi, in caso di aggiudicazione, ad avere la disponibilità dei mezzi e delle attrezzature per tutta la durata del contratto.
Il possesso della certificazione UNI EN ISO 9001 consente la riduzione della garanzia provvisoria ai sensi dell'art. 106.
""" + CODA


def regole(t, quando):
    r = analizza_testo("x", t, quando)
    return sorted({g for y in r["trovate"] for g in y["regole"]}), r


def test_clausole_censurate_tutte_trovate():
    g, r = regole(SBAGLIATO, date(2025, 6, 1))
    assert r["blocco"] and g == ["R1", "R3", "R4", "R5", "R6"]


def test_disciplinare_conforme_nessun_rilievo():
    g, _ = regole(GIUSTO, date(2025, 6, 1))
    assert g == []


def test_bando_anteriore_al_correttivo_finestra_triennale_ammessa():
    g, r = regole(SBAGLIATO, date(2024, 9, 1))
    assert "R1" not in g and "R3" not in g and {"R1", "R3"} <= {x for y in r["previgenti"] for x in y["regole"]}
    assert {"R4", "R5", "R6"} <= set(g)
