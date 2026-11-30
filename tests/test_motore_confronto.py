import importlib
from pathlib import Path

from bisso.affermazioni import compatibili, estrai, leggi_numero
from bisso.ingest import Documento

cf = importlib.import_module("bisso.rilevatori.confronti")


def _doc(k, testo, nome=None):
    return Documento(k, k, Path(nome or f"{k}.md"), [testo])


def test_numeri_nelle_due_lingue():
    assert leggi_numero("1.234,56", "it") == (1234.56, 2)
    assert leggi_numero("1,234.56", "en") == (1234.56, 2)
    assert leggi_numero("45.500", "it")[0] == 45500
    assert leggi_numero("1.234", "en")[0] == 1.234


def test_arrotondamento_compatibile():
    a = estrai("a", ["La copertura media è pari al 45%."])[0]
    b = estrai("b", ["La copertura media è pari al 45,3%."])[0]
    c = estrai("c", ["La copertura media è pari al 48%."])[0]
    assert compatibili(a, b) and not compatibili(a, c)


def test_stessa_voce_valori_diversi_tra_documenti():
    docs = {"rel": _doc("rel", "La durata del progetto è di 36 mesi."),
            "off": _doc("off", "La durata del progetto è di 24 mesi.")}
    r = cf.rileva(docs)
    assert len(r) == 1 and r[0].certezza == "alta" and len(r[0].citazioni) == 2


def test_italiano_contro_inglese():
    docs = {"bando": _doc("bando", "La scadenza per la presentazione delle domande è il 15 marzo 2026."),
            "call": _doc("call", "The submission deadline for applications is 31 March 2026.")}
    assert any("data" in x.titolo for x in cf.rileva(docs))


def test_soggetti_o_periodi_diversi_non_sono_discordanze():
    docs = {"a": _doc("a", "Il costo annuo della connettività per la sede di Napoli è di 30.000 €."),
            "b": _doc("b", "Il costo annuo della connettività per la sede di Ischia è di 12.000 €."),
            "c": _doc("c", "Nel 2025 il costo annuo della connettività era di 28.000 €."),
            "d": _doc("d", "Nel 2026 il costo annuo della connettività è di 31.000 €.")}
    assert cf.rileva(docs) == []


def test_aggregato_uguale_a_una_sola_parte():
    docs = {"rel": _doc("rel", "Il costo del servizio è pari a 31.200 € annui per le sedi di Alfa e Beta."),
            "off": _doc("off", "Costi annui per sede:\nAlfa: 31.200 €\nBeta: 16.000 €\n")}
    r = cf.rileva(docs)
    assert any("una sola parte" in x.titolo for x in r)
    # se il valore è la somma, nessun allarme
    docs["rel"] = _doc("rel", "Il costo del servizio è pari a 47.200 € annui per le sedi di Alfa e Beta.")
    assert not any("una sola parte" in x.titolo for x in cf.rileva(docs))


def test_testo_contro_codice():
    docs = {"paper": _doc("paper", "We advect the particles with a timestep of 10 minutes."),
            "script": _doc("script", 'out = run(\n    dt=np.timedelta64(10, "m"),\n)\nrelease_dt = np.timedelta64(12, "h")\n',
                           "script.py")}
    assert cf.rileva(docs) == []
    assert any(e["b"].startswith("script") for e in cf.REGISTRO["esempi_concordi"])
    docs["paper"] = _doc("paper", "We advect the particles with a timestep of 5 minutes.")
    assert len(cf.rileva(docs)) == 1


def test_banco_mutazioni():
    from bisso.mutazioni import esegui
    docs = {"rel": _doc("rel", "La durata del progetto è di 36 mesi. Il costo complessivo del progetto è di 120.000 €."),
            "all": _doc("all", "Durata del progetto: 36 mesi.\nCosto complessivo del progetto: 120.000 €.")}
    r = esegui(docs, None, n=10, seme=3).riepilogo()
    assert r["rilievi_sul_originale"] == 0 and r["mutazioni"] == 2 and r["trovate"] == 2


def test_chiavi_bib_e_figure_markdown():
    rinvii = importlib.import_module("bisso.rilevatori.rinvii")
    docs = {"paper": _doc("paper", "Come in [@Lange2017; @Assente2020], vedi Figure 1.\n\n![Schema](a.png)\n", "paper.md"),
            "bib": _doc("bib", "@article{Lange2017,\n title={x}}\n", "paper.bib")}
    r = rinvii.rileva(docs)
    assert [x.titolo for x in r] == ["paper: la chiave bibliografica Assente2020 non è nel file .bib"]


def test_ripartizioni_e_articoli_del_presente():
    rip = importlib.import_module("bisso.rilevatori.ripartizioni")
    rinvii = importlib.import_module("bisso.rilevatori.rinvii")
    t = ("Capitolato tecnico.\n- 30% dell'importo contrattuale a titolo di anticipo;\n- 40% dell'importo contrattuale al termine "
         "dei primi sei mesi;\n- 40% dell'importo contrattuale al termine dell'attività.\nIl punteggio è sino ad un massimo "
         "di 80 punti di cui sino a 50 tabellari e sino a 40 discrezionali.\nAi sensi dell'articolo 32, comma 8, del presente "
         "codice. Penali di cui all'articolo 16 del presente contratto.\n")
    r = rip.rileva({"cap": _doc("cap", t)})
    assert sorted(x.titolo.split(":")[1].strip()[:12] for x in r) == ["le parti sup", "le quote «im"]
    titoli = [x.titolo for x in rinvii.rileva({"cap": _doc("cap", t)})]
    assert any("presente codice" in x for x in titoli) and any("articolo 16" in x for x in titoli)
    ok = "- 30% dell'importo contrattuale;\n- 70% dell'importo contrattuale.\n80 punti, di cui 50 tabellari e 30 discrezionali."
    assert rip.rileva({"c": _doc("c", ok)}) == []


def test_tabella_punteggi():
    rip = importlib.import_module("bisso.rilevatori.ripartizioni")
    t = ("Il punteggio è attribuito sino ad un massimo di 80 punti.\n\n"
         "#   Criteri di valutazione   Punti   sub criteri\n"
         "                             MAX\n"
         "C1  qualità                  20      esperienza\n"
         "C2  sicurezza                15      certificazione\n"
         "C3  team                     40      organizzazione\n")
    assert [r.titolo for r in rip.rileva({"d": _doc("d", t)})] == ["d: i criteri della tabella valgono 75 punti, il testo ne dichiara 80"]
    assert rip.rileva({"d": _doc("d", t.replace("40", "45"))}) == []


def test_nomi_e_parti_dell_offerta():
    nm = importlib.import_module("bisso.rilevatori.nomi")
    rip = importlib.import_module("bisso.rilevatori.ripartizioni")
    docs = {"v": _doc("v", "Offerte di Marimar Italia, Marimar e Marimar. Punteggio di Mariamr Italia: 63.\n"),
            "o": _doc("o", "Valore dell'offerta per il lotto 1    0,10 Euro\nCosti di sicurezza aziendali compresi "
                           "nell'Offerta:\n     15,00 (Euro)\n")}
    assert [r.titolo for r in nm.rileva(docs)] == ["v: «Mariamr» (1 volta/e) è probabilmente «Marimar» (3 volte nel fascicolo)"]
    assert any("superiori all'offerta" in r.titolo for r in rip.rileva(docs))
    g = _doc("g", "Importo totale a base d’asta 72459,02\nGaranzia pari al 2% del prezzo base dell’appalto e "
                  "precisamente di importo pari ad € 2812.11.\n")
    assert any("2%" in r.titolo for r in rip.rileva({"g": g}))
    g.pagine = [g.pagine[0].replace("2812.11", "1449.18")]
    assert rip.rileva({"g": g}) == []


def test_vetrina(tmp_path):
    import json
    from bisso.vetrina import costruisci
    c = tmp_path / "gare" / "x"
    (c / "esiti").mkdir(parents=True)
    (c / "caso.json").write_text(json.dumps({"titolo": "Gara X", "categoria": "gare", "nota": "prova"}), encoding="utf-8")
    (c / "esiti" / "risultati.json").write_text(json.dumps({"bisso": "0.7.0", "riepilogo": {"rilievi": 1, "verificati": 1,
        "critici": 1}, "documenti": {"a": {}}, "percorso_di_revisione": [{"gravita": "alta", "titolo": "Quote al 110%",
        "certezza": "alta"}]}), encoding="utf-8")
    out = costruisci([c], tmp_path / "index.html")
    t = out.read_text(encoding="utf-8")
    assert "Gara X" in t and "Quote al 110%" in t and "gare/x/esiti/regia.html" in t


def test_define_c_e_campi_di_bit():
    from bisso.affermazioni import estrai
    t = "#define MAX_PATH 260\n#define FLAG_X 0x10000000\nstruct s { UCHAR Recipient:2; };\n"
    a = {x.dimensione: x.valore for x in estrai("h", [t], codice=True) if x.tipo == "parametro"}
    assert a == {"parametro:max_path": 260.0, "parametro:flag_x": float(0x10000000)}
