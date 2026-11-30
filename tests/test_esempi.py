"""Gli esempi pubblici sono anche test di regressione: gli esiti attesi sono scritti qui."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from bisso.analisi import analizza
from bisso.banco import banco_verificatore
from bisso.modello import Caso
from bisso.verifica import Impostazioni

ESEMPI = Path(__file__).resolve().parents[1] / "esempi"


def test_gara(tmp_path):
    ris = analizza(Caso.carica(ESEMPI / "gara-fittizia"))
    stato = {r.id: (r.verificato, r.critico) for r in ris.rilievi}
    assert stato["M1"] == (False, False)                     # proposta inventata: respinta
    assert stato["A1"] == (True, True)                       # contraddizione 4 ore / 8 ore
    assert stato["CO-S-ALFA"] == (True, True)                # somma che non torna
    assert stato["RQ-R1-BETA"] == (True, True)               # 15 giorni invece di 30: l'ancora numerica lo blocca
    assert "RQ-R1-ALFA" not in stato
    assert ris.celle[("R2", "ALFA")]["stato"] == "contraddetto"
    assert ris.percorso[0].critico
    out = ris.salva(tmp_path)
    assert json.loads(out["risultati"].read_text(encoding="utf-8"))["riepilogo"]["respinti"] == ["M1"]


def test_m1_respinta_anche_se_tollerante():
    ris = analizza(Caso.carica(ESEMPI / "gara-fittizia"), Impostazioni("tollerante"))
    assert not next(r for r in ris.rilievi if r.id == "M1").verificato
    ris = analizza(Caso.carica(ESEMPI / "gara-fittizia"), Impostazioni("tollerante", ancore_numeriche=False))
    assert next(r for r in ris.rilievi if r.id == "M1").verificato   # senza ancore passerebbe: il motivo delle ancore


def test_manoscritto():
    ris = analizza(Caso.carica(ESEMPI / "manoscritto-fittizio"), offline=True)
    titoli = " | ".join(r.titolo for r in ris.rilievi if r.verificato)
    assert titoli.count("p-value incompatibile") == 2
    assert "ritrattato" in titoli and "DOI inesistente" in titoli
    assert "Tabella 3" in titoli and "Figura 2" in titoli and "Tabella 1" not in titoli
    assert "GRIM" in titoli and "3.25" not in titoli


def test_banco_ancore():
    ris = analizza(Caso.carica(ESEMPI / "gara-fittizia"))
    prove = banco_verificatore(ris.docs, [c for r in ris.rilievi for c in r.citazioni if c.trovata], n=20)
    def tasso(op, conf):
        xs = [p for p in prove if p.operatore == op and p.configurazione == conf]
        return sum(p.corretta for p in xs) / len(xs)
    assert tasso("numero", "tollerante") == 1.0 and tasso("numero", "tollerante senza ancore") < 0.5
    assert tasso("refuso", "tollerante") == 1.0 and tasso("refuso", "normalizzato") == 0.0
    assert tasso("nessuna", "identico") == 1.0


@pytest.mark.skipif(shutil.which("node") is None, reason="node non disponibile")
def test_regia_js_valido(tmp_path):
    out = analizza(Caso.carica(ESEMPI / "gara-fittizia")).salva(tmp_path)
    pagina = out["regia"].read_text(encoding="utf-8")
    script = pagina.split("<script>")[1].split("</script>")[0]
    (tmp_path / "s.js").write_text(script, encoding="utf-8")
    subprocess.run(["node", "--check", str(tmp_path / "s.js")], check=True)


def test_cli(tmp_path):
    from bisso.cli import main
    main(["analizza", str(ESEMPI / "manoscritto-fittizio"), "--out", str(tmp_path / "o"), "--offline"])
    assert (tmp_path / "o" / "regia.html").exists() and (tmp_path / "o" / "report.html").exists()
