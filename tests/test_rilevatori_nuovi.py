"""Rilevatori della versione 0.4 su testi sintetici (nessun dato reale)."""
import json
from pathlib import Path

import pytest

from bisso.aggregati import Media
from bisso.fonti import Fonti
from bisso.ingest import Documento
from bisso.modello import Citazione
from importlib import import_module

coordinate, norme, rinvii, samuelson, termini = (import_module(f"bisso.rilevatori.{m}")
                                                 for m in ("coordinate", "norme", "rinvii", "samuelson", "termini"))
from bisso.rilevatori._testo import numero
from bisso.verifica import Impostazioni


def doc(id_, testo):
    return Documento(id_, id_, Path(f"{id_}.md"), [testo])


def test_numero_all_italiana():
    assert numero("1.367.303,03") == 1367303.03
    assert numero("0,053") == 0.053
    assert numero("0.053") == 0.053          # non è un separatore delle migliaia
    assert numero("24, 2") == 24.2


def test_samuelson_limite():
    # media 34,9 ± 17: un massimo di 115,9 richiede almeno 25 osservazioni
    assert samuelson.n_minimo(34.9, 17, 115.9) >= 24
    assert samuelson.n_minimo(47.6, 15, 62.6) <= 5      # compatibile con i 5-6 fasci della sub-area
    d = doc("r", "Su un totale di 12 fasci analizzati. Media complessiva di 34,9 ± 17 mg e un massimo di 115,9 mg.")
    out = samuelson.rileva({"r": d})
    assert out and out[0].tipo == "statistica" and out[0].certezza == "da verificare"


def test_utm_meridiano_centrale():
    E, N, z = coordinate.utm(45.0, 15.0)
    assert z == 33 and abs(E - 500000) < 0.01 and abs(N - 0.9996 * 4984944.378) < 0.5


def test_coordinate_punto_anomalo():
    t = ("A 40°44' 58,80'' N / 13° 54' 14,64'' E\nB 40°45' 2,96'' N / 13° 54' 0,14'' E\n"
         "C 40° 45' 7,12'' N / 13° 54' 2,27'' E\nD 40° 45' 3,71'' N / 13° 51' 16,59'' E\n")
    out = coordinate.rileva({"x": doc("x", t)})
    assert any("cade a" in r.titolo for r in out)


def test_media_numerosita_implicita():
    m = Media("M", "prova", ("14,5", Citazione("d", "14,5")),
              [("10,0", Citazione("d", "10,0")), ("20,0", Citazione("d", "20,0"))], [6, 6])
    m.esegui({"d": doc("d", "valori 14,5 10,0 20,0")}, Impostazioni())
    assert (6, 6) not in m.compatibili and (6, 5) in m.compatibili


def test_norme_estrazione():
    t = ("Direttiva 91/271/CEE del Consiglio; Direttiva (UE) 2024/3019; ai sensi dell'art. 17, comma 8 del "
         "d.lgs. n. 36/2023 e dell'art.50 comma 1, lett. b del D.lgs n. 36/23.")
    r = norme.estrai({"t": doc("t", t)})
    celex = {x["celex"] for x in r if x["ambito"] == "UE"}
    assert {"31991L0271", "32024L3019"} <= celex
    it = [x for x in r if x["ambito"] == "IT"]
    assert all(x["chiave"] == "dlgs:36/2023" for x in it)
    assert it[0]["articolo"][0] == "17" and it[0]["articolo"][2] == "8"
    assert it[1]["articolo"][0] == "50" and it[1]["articolo"][3] == "b"


def test_norme_celex_inesistente_da_cache(tmp_path):
    f = Fonti(cache=tmp_path, offline=True)
    f.registra_voce("eurlex", "31991L2717", None, f.SPARQL_UE, "2026-01-01", "test")
    f.registra_voce("eurlex-data", "31991L@1991-05-21",
                    {"31991L0271": "Direttiva 91/271/CEE del Consiglio, del 21 maggio 1991, concernente il trattamento delle acque reflue urbane"},
                    f.SPARQL_UE, "2026-01-01", "test")
    d = doc("c", "il mancato recepimento della direttiva 91/2717/CEE del Consiglio del 21 maggio 1991 concernente il "
                 "trattamento delle acque reflue urbane per l'agglomerato")
    out = norme.rileva({"c": d}, fonti=f)
    assert out and out[0].tipo == "citazionale" and out[0].esterne[0].conferma
    assert "31991L0271" in out[0].spiegazione


def test_termini_scadenza_prima_della_firma():
    t = ("Il termine ultimo per il completamento di ogni eventuale chiarimento resta fissato al 10 novembre 2026.\n"
         "Firma A 02.11.2026 17:14:52 GMT+01:00\nFirma B 11.11.2026 09:28:56 GMT+01:00")
    out = termini.rileva({"c": doc("c", t)})
    assert out and out[0].tipo == "clausola"


def test_campo_rotto_e_indice():
    t = ("INDICE\n5.1. DEFINIZIONE DI MISURE ......... Errore. Il segnalibro non è\n definito.\n"
         "6. BIBLIOGRAFIA .......... 41\n\n5.1. AZIONI DI MITIGAZIONE E DEFINIZIONE DELLE EVENTUALI MISURE\n6. BIBLIOGRAFIA\n")
    out = rinvii.rileva({"r": doc("r", t)})
    titoli = " ".join(r.titolo for r in out)
    assert "riferimento interno rotto" in titoli and "l'indice chiama §5.1" in titoli


def test_gui_prepara_caso(tmp_path):
    from bisso.gui import _requisiti, prepara_caso
    cfg = {"documenti": [{"id": "rel", "nome": "rel.md", "ruolo": "principale"},
                         {"id": "old", "nome": "old.md", "ruolo": "versione_precedente", "versione_di": "rel"}],
           "rilevatori": ["rinvii"], "requisiti": "R1 | Titolo | frase attesa\nR2 | Altro | x; y | facoltativo"}
    cart = prepara_caso(tmp_path, cfg, {"rel.md": b"testo", "old.md": b"testo vecchio"})
    c = json.loads((cart / "caso.json").read_text(encoding="utf-8"))
    assert c["documenti"]["old"]["versione_di"] == "rel" and c["requisiti"][1]["obbligatorio"] is False
    assert c["requisiti"][1]["cerca"] == ["x", "y"]
    with pytest.raises(ValueError):
        prepara_caso(tmp_path, {"documenti": [{"id": "a", "nome": "a.exe", "ruolo": "principale"}]}, {"a.exe": b"x"})
