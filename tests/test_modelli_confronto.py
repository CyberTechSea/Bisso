"""Libreria dei modelli, editor, confronto fra testi, guida."""
import json
from pathlib import Path

import pytest

from bisso import editor_modelli as E
from bisso import libreria as L
from bisso import scheletro as S
from bisso import sintenia_testi as T

RADICE = Path(__file__).resolve().parents[1]


def test_libreria_distribuita():
    el = L.elenco()
    assert {"anac-2017", "anac-2021", "piao-2022"} <= set(el)
    for m in el.values():
        assert L.valida(m) == [], m["id"]
    assert set(L.gruppo("ANAC bando tipo")) == {"ANAC 1/2017", "ANAC 1/2021"}
    assert L.carica("piao-2022").estrazione == "forma"
    # le costanti storiche vengono dai JSON
    assert S.MODELLO_ANAC_2017[0][0] == "premesse" and len(S.MODELLO_ANAC_2021) == 30


def test_valida_segnala_gli_errori():
    m = {"nome": "", "sezioni": [{"chiave": "a", "titolo": "A", "riconosci": "("},
                                  {"chiave": "a", "titolo": "", "riconosci": "B"}]}
    err = " ".join(L.valida(m))
    assert "nome" in err and "tre sezioni" in err and "ripetuta" in err and "espressione non valida" in err


def test_salva_nella_cartella_utente(tmp_path, monkeypatch):
    monkeypatch.setenv("BISSO_MODELLI", str(tmp_path))
    m = {"nome": "Relazione istruttoria di prova", "categoria": "istruttorie",
         "sezioni": [{"chiave": k, "titolo": k.title(), "riconosci": k.upper()} for k in ("premessa", "istruttoria", "conclusioni")]}
    p = L.salva(m)
    assert p.parent == tmp_path and p.name == "relazione-istruttoria-di-prova.json"
    el = L.elenco()
    assert el["relazione-istruttoria-di-prova"]["origine"] == "utente"
    # una copia dell'utente sostituisce il modello distribuito con lo stesso id
    piao = json.loads(json.dumps(el["piao-2022"]))
    piao["nome"] = "PIAO modificato"
    L.salva(piao)
    assert L.elenco()["piao-2022"]["nome"] == "PIAO modificato"
    with pytest.raises(ValueError):
        L.salva({"nome": "x", "sezioni": []})


def test_espressione_di_partenza():
    import re
    rx = L.espressione("12. CRITERIO DI AGGIUDICAZIONE")
    assert re.search(rx, "17. CRITERI DI AGGIUDICAZIONE") and not re.search(rx, "CRITERI AMBIENTALI MINIMI")
    assert L.espressione("Introduzione") == r"\bINTRODUZIO"          # la I iniziale non è un numero romano
    assert "UTILIZZAZIO" in L.espressione("Regole di condotta per l’utilizzazione")


DOC = """DISCIPLINARE DI GARA

1. PREMESSE
Testo.
2. OGGETTO DELL'APPALTO
Testo.
3. DURATA DEL CONTRATTO
Testo.
4. REQUISITI DI PARTECIPAZIONE
Testo.
5. CRITERIO DI AGGIUDICAZIONE
Testo.
6. CHIARIMENTI FINALI
Testo.
"""


def test_da_testo_e_prova():
    sez = E.da_testo(DOC)
    assert [s["chiave"] for s in sez][:3] == ["premesse", "oggetto-dell", "durata-contratto"]
    m = {"nome": "Mini", "sezioni": sez[:5]}
    altro = DOC.replace("3. DURATA DEL CONTRATTO", "3. TEMPI DI ESECUZIONE")
    r = E.prova(m, {"a": DOC, "b": DOC, "c": altro})
    cop = {s["chiave"]: s["documenti"] for s in r["sezioni"]}
    assert cop["premesse"] == 3 and cop["durata-contratto"] == 2
    assert r["candidati"] == [] or all(c["documenti"] >= 2 for c in r["candidati"])
    assert E.prova({"nome": "", "sezioni": []}, {"a": DOC})["errori"]


def test_tratti_comuni():
    a = "uno due tre quattro cinque sei sette otto nove dieci undici dodici " * 1 + "fine diversa qui"
    b = "inizio altro testo uno due tre quattro cinque sei sette otto nove dieci undici dodici coda"
    t = T.tratti(a, b, n=8)
    assert len(t) == 1 and t[0][1] - t[0][0] == 12
    assert T.tratti("a b c", "a b c", n=8) == []


def test_confronto_classifica_in_sede_e_spostato():
    brano = " ".join(f"parola{i}" for i in range(30))
    x = f"1. PREMESSE\nTesto.\n2. OGGETTO\n{brano}\n3. DURATA\naltro testo qui\n4. REQUISITI\nr\n5. GARANZIE\ng\n6. CHIARIMENTI\nc\n"
    y = f"1. PREMESSE\nTesto.\n2. OGGETTO\nniente\n3. DURATA\n{brano}\n4. REQUISITI\nr\n5. GARANZIE\ng\n6. CHIARIMENTI\nc\n"
    z = f"1. PREMESSE\nUn inizio del tutto diverso.\n2. OGGETTO\n{brano}\n3. DURATA\nd\n4. REQUISITI\nr\n5. GARANZIE\ng\n6. CHIARIMENTI\nc\n"
    mod = {"m": L.Sezioni([(k.lower(), k, k) for k in ("PREMESSE", "OGGETTO", "DURATA", "REQUISITI", "GARANZIE", "CHIARIMENTI")])}
    sks = {k: S.estrai(k, t, mod) for k, t in {"x": x, "y": y, "z": z}.items()}
    r = T.confronta({"x": x, "y": y, "z": z}, ["x", "y", "z"], sks)
    stati = [{t["stato"] for t in c["tratti"] if t["parole"] >= 30} for c in r["coppie"]]
    assert stati == [{"spostato"}, {"spostato"}]
    r = T.confronta({"x": x, "z": z}, ["x", "z"], sks)
    lungo = max(r["coppie"][0]["tratti"], key=lambda t: t["parole"])
    assert lungo["stato"] == "in sede" and lungo["sez_a"] == "oggetto" and "parola0" in lungo.get("estratto", "")


def test_guida_coincide_e_si_rende():
    from bisso.guida import FILE, html_guida, md_html
    assert FILE.read_text(encoding="utf-8") == (RADICE / "docs" / "laboratorio.md").read_text(encoding="utf-8")
    h = html_guida()
    assert "<h1" in h and "<table>" in h and "/guida/img/lab_confronto.png" in h
    assert "<code>LAVORO AGILE|SMART WORKING|\\bPOLA\\b</code>" in md_html("| a | b |\n|---|---|\n| x | `LAVORO AGILE\\|SMART WORKING\\|\\bPOLA\\b` |")
    for img in ("lab_analisi", "lab_confronto", "lab_modelli"):
        assert (FILE.parent / "guida_img" / f"{img}.png").exists()
