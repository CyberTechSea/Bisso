"""Testo contro codice e controprova sui file originali (dati sintetici)."""
import pytest
import json
from importlib import import_module

from bisso.analisi import analizza
from bisso.ingest import carica
from bisso.modello import Caso

codice = import_module("bisso.rilevatori.codice")


def _caso(tmp_path):
    (tmp_path / "metodi.md").write_text(
        "Il modello usa un learning rate di 0.01 e un seme 42. Abbiamo usato scikit-learn 1.2. "
        "Lo script prepara.py e la funzione stima_densita() producono le figure.", encoding="utf-8")
    (tmp_path / "train.py").write_text("learning_rate = 0.001\nrandom_state = 42\n\ndef allena():\n    pass\n",
                                       encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("numpy==1.26.4\nscikit-learn==1.3.2\n", encoding="utf-8")
    caso = {"titolo": "prova", "modalita": "multiplo",
            "documenti": {"testo": {"titolo": "Metodi", "file": "metodi.md", "ruolo": "principale"},
                          "codice": {"titolo": "Addestramento", "file": "train.py", "ruolo": "allegato"},
                          "req": {"titolo": "Requisiti", "file": "requirements.txt", "ruolo": "allegato"}},
            "rilevatori": ["codice"], "fonti": {"offline": True}}
    (tmp_path / "caso.json").write_text(json.dumps(caso), encoding="utf-8")
    return Caso.carica(tmp_path)


def test_codice_letto_a_blocchi(tmp_path):
    f = tmp_path / "a.py"
    f.write_text("\n".join(f"x{i} = {i}" for i in range(300)), encoding="utf-8")
    assert len(carica("a", "a", f).pagine) == 3


def test_testo_contro_codice(tmp_path):
    ris = analizza(_caso(tmp_path), offline=True)
    titoli = " | ".join(r.titolo for r in ris.rilievi)
    assert "learning rate" in titoli and "0.001" in titoli          # parametro diverso
    assert "scikit-learn 1.2" in titoli                              # versione diversa
    assert "prepara.py" in titoli and "stima_densita" in titoli      # file e funzione assenti
    assert not any("seme" in r.titolo for r in ris.rilievi)          # il seme coincide
    assert any(c["stato"] == "conforme" and "random_state" in c["identificativo"] for c in ris.consultazioni)


def test_controprova(tmp_path):
    ris = analizza(_caso(tmp_path), offline=True)
    rie = ris.controprova.riepilogo()
    assert rie["citazioni"] > 0 and rie["non_ritrovate"] == 0 and not rie["file_cambiati"]
    assert all(v == "robusta" for v in ris.controprova.per_rilievo.values())


def _pdf_sintetico(p):
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")
    c = canvas.Canvas(str(p))
    c.drawString(72, 750, "Il servizio di manutenzione dura trentasei mesi.")
    c.save()


def test_seconda_lettura_senza_pdftotext(tmp_path, monkeypatch):
    """Sul Mac senza poppler la controprova non deve cadere in «FileNotFoundError»."""
    import builtins
    import shutil
    from bisso import controprova
    p = tmp_path / "a.pdf"
    _pdf_sintetico(p)
    monkeypatch.setattr(shutil, "which", lambda *_: None)
    vero = builtins.__import__

    def senza_pdfminer(nome, *a, **k):
        if nome.startswith("pdfminer"):
            raise ImportError(nome)
        return vero(nome, *a, **k)
    monkeypatch.setattr(builtins, "__import__", senza_pdfminer)
    nome, pagine = controprova._seconda_lettura(p)
    assert nome.startswith("pypdf layout")
    assert "trentasei" in "".join(pagine)


def test_messaggio_programma_mancante():
    from bisso.controprova import _spiega
    e = FileNotFoundError(2, "No such file or directory", "pdftotext")
    assert "pdftotext non installato" in _spiega(e)
    assert "FileNotFoundError" not in _spiega(e)
