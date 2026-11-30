"""Applicazione unica: avvio, fascicolo e corpus sullo stesso server, ponti fra i due, modello unico."""
import json
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from bisso import app, gui, lab, libreria, schema

RADICE = Path(__file__).resolve().parents[1]
GARA = RADICE / "esempi" / "gara-fittizia"

SEZ = ["PREMESSE", "OGGETTO DELL'APPALTO", "DURATA DEL CONTRATTO", "REQUISITI DI PARTECIPAZIONE",
       "GARANZIA PROVVISORIA", "CRITERIO DI AGGIUDICAZIONE", "CHIARIMENTI"]
PAROLE = "alfa beta gamma delta epsilon zeta theta iota kappa lambda sigma omega".split()
BRANI = {g: " ".join(f"{p} clausola speciale {('rossa', 'verde')[g]} {q}" for p, q in zip(PAROLE, reversed(PAROLE))) for g in (0, 1)}
PROPRIE = "uno due tre quattro cinque sei sette otto nove dieci".split()


def _disciplinare(i: int, gruppo: int) -> str:
    righe = []
    for n, s in enumerate(SEZ, 1):
        righe.append(f"{n}. {s}")
        righe.append(f"Testo comune della sezione {s.lower()} per tutti i documenti del corpus di prova. "
                     f"Documento {PROPRIE[i]} con parole sue proprie {PROPRIE[i]}esimo e variante {PROPRIE[i]}ina.")
        if n == 3:
            righe.append(BRANI[gruppo])
    return "\n".join(righe) + "\n"


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    d = tmp_path_factory.mktemp("corpus")
    for i in range(6):
        (d / f"ENTE{i % 2}_{2020 + i}_disc.txt").write_text(_disciplinare(i, i % 2), encoding="utf-8")
    return d


@pytest.fixture(scope="module")
def servizio(tmp_path_factory):
    base = tmp_path_factory.mktemp("casi")
    srv = app.server(0, cartella=base, esiti_lab=tmp_path_factory.mktemp("esiti"))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", base
    srv.shutdown()


def _get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.status, r.read()


def _post(url, obj):
    r = urllib.request.Request(url, data=json.dumps(obj).encode(), method="POST")
    with urllib.request.urlopen(r, timeout=120) as x:
        return json.load(x)


def test_pagine_sullo_stesso_server(servizio):
    u, _ = servizio
    assert b"Un corpus" in _get(u + "/")[1]
    assert b"Nuova analisi di coerenza" in _get(u + "/fascicolo")[1]
    assert b"laboratorio" in _get(u + "/corpus")[1]
    assert _get(u + "/caso")[1] == b"{}"
    assert json.loads(_get(u + "/modelli")[1])["modelli"]
    assert _get(u + "/guida")[0] == 200


def test_rileva(corpus, tmp_path):
    assert app.rileva(str(GARA))["modo"] == "fascicolo"                  # c'è un caso.json
    r = app.rileva(str(corpus))
    assert r["modo"] == "corpus" and r["documenti"] == 6
    (tmp_path / "a.txt").write_text("1. PREMESSE\nx\n", encoding="utf-8")
    assert app.rileva(str(tmp_path))["modo"] == "fascicolo"              # troppo pochi documenti
    assert app.rileva(str(tmp_path / "a.txt"))["modo"] == "fascicolo"
    assert "errore" in app.rileva(str(tmp_path / "manca"))


def test_caso_da_percorso(corpus, tmp_path):
    cart = gui.caso_da_percorso(tmp_path, corpus)
    c = json.loads((cart / "caso.json").read_text(encoding="utf-8"))
    ruoli = [d["ruolo"] for d in c["documenti"].values()]
    assert ruoli.count("principale") == 1 and len(ruoli) == 6
    assert all(Path(d["file"]).is_absolute() for d in c["documenti"].values())   # i documenti restano dove sono
    assert c["rilevatori"]
    assert gui.caso_da_percorso(tmp_path, GARA) == GARA.resolve()


def test_fascicolo_analisi_e_ponte_verso_il_corpus(servizio):
    u, _ = servizio
    corpo = (b'--X\r\nContent-Disposition: form-data; name="config"\r\n\r\n' +
             json.dumps({"caso": str(GARA), "offline": True}).encode() + b"\r\n--X--\r\n")
    r = urllib.request.Request(u + "/analizza", data=corpo, headers={"Content-Type": "multipart/form-data; boundary=X"}, method="POST")
    with urllib.request.urlopen(r, timeout=120) as x:
        o = json.load(x)
    assert o["riepilogo"]["rilievi"] > 0 and "principale" in o
    assert _get(u + o["report"])[0] == 200 and _get(u + o["regia"])[0] == 200


def test_corpus_con_documento_in_esame_e_ponte_verso_il_fascicolo(servizio, corpus, tmp_path):
    u, base = servizio
    esterno = tmp_path / "ESTERNO_2025_disc.txt"
    esterno.write_text(_disciplinare(9, 1), encoding="utf-8")
    lav = lab.Lavoro({"cartella": str(corpus), "modello": "emerso", "bootstrap": 4, "ml": False, "rete": False,
                      "ld": False, "documento": str(esterno), "esterni": False})
    lab.esegui(lav, tmp_path / "esiti")
    tipi = {e["tipo"]: e for e in lav.eventi}
    assert "errore" not in tipi, tipi.get("errore")
    p = tipi["popolazione"]
    assert p["incluso"] and p["vicini"]
    # il documento esterno porta il brano del gruppo 1: i suoi vicini più stretti sono i documenti di ENTE1
    assert p["vicini"][0]["id"].startswith("ENTE1")
    assert tipi["confronto"]["documenti"][0]["id"] == p["id"]
    # dal corpus al fascicolo: il file di una foglia diventa un caso
    r = _post(u + "/fascicolo/da-corpus", {"cartella": str(corpus), "id": "ENTE0_2020_disc"})
    c = json.loads(_get(u + "/caso?caso=" + urllib.request.quote(r["caso"]))[1])
    assert c["documenti"][0]["nome"] == "ENTE0_2020_disc.txt"


SCHEMA = {
    "titolo": "Relazione di prova",
    "documento": "/percorso/riservato/relazione.pdf",
    "parti": {"premessa": "PREMESS", "metodi": "METODI", "risultati": "RISULTATI", "conclusioni": "CONCLUSIONI"},
    "elementi": [{"chiave": "e1", "titolo": "Mappa dei campionamenti", "cerca": "MAPPA", "in": ["risultati"],
                  "obbligo": "contrattuale", "fonte": {"doc": "contratto", "rif": "Art. 2", "testo": "una mappa"}}],
}


def test_schema_e_modello_sono_lo_stesso_formato(tmp_path, monkeypatch):
    monkeypatch.setenv("BISSO_MODELLI", str(tmp_path / "lib"))
    f = tmp_path / "schema.json"
    f.write_text(json.dumps(SCHEMA), encoding="utf-8")
    p = libreria.importa(f, categoria="istruttorie")
    m = json.loads(p.read_text(encoding="utf-8"))
    assert "documento" not in m                                   # i percorsi del caso non entrano nella libreria
    assert [s["chiave"] for s in m["sezioni"]] == ["premessa", "metodi", "risultati", "conclusioni"]
    assert m["elementi"][0]["fonte"]["rif"] == "Art. 2"
    # un modello del corpus diventa uno schema per il singolo documento
    sc = schema.carica_schema("piao-2022")
    assert len(sc["elementi"]) == 11 and sc["elementi"][0]["cerca"] == "ANAGRAFIC"
    doc = tmp_path / "rel.txt"
    doc.write_text("1. PREMESSA\nx\n2. METODI\ny\n3. RISULTATI\nLa mappa dei punti.\n4. CONCLUSIONI\nz\n", encoding="utf-8")
    r = schema.esegui(p.stem, doc)
    assert r["confronto"]["righe"][0]["esito"] in ("titolo", "solo nel testo")


def test_corpus_senza_caratteri_informativi_da_un_errore_chiaro(tmp_path):
    for i in range(5):
        (tmp_path / f"X_{i}.txt").write_text(_disciplinare(0, 0).replace("uno", "x"), encoding="utf-8")
    lav = lab.Lavoro({"cartella": str(tmp_path), "modello": "emerso", "bootstrap": 2, "ml": False, "rete": False, "ld": False})
    lab.esegui(lav, tmp_path / "esiti")
    err = [e for e in lav.eventi if e["tipo"] == "errore"]
    assert err and "nessun carattere informativo" in err[0]["messaggio"]


def test_confronto_con_un_modello_dal_fascicolo(servizio, tmp_path):
    u, base = servizio
    doc = tmp_path / "relazione_finale.txt"
    doc.write_text("1. PREMESSA\nx\n2. METODI\ny\n3. RISULTATI\nLa mappa dei punti.\n4. CONCLUSIONI\nz\n", encoding="utf-8")
    caso = _post(u + "/fascicolo/prepara", {"percorso": str(doc)})["caso"]
    r = _post(u + "/fascicolo/schema", {"caso": caso, "modello": "piao-2022"})
    assert r["elementi"] == 11 and r["assenti"] >= 1
    assert b"<html" in _get(u + r["pagina"])[1][:200].lower()
