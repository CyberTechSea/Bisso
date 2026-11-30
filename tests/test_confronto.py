import json
import random
import shutil
import subprocess
from pathlib import Path

import pytest

from bisso.confronto import ancora_numerica, ancora_polarita, confronta, jaccard, normalizzato, sellers
from bisso.ingest import normalizza

import bisso

JS = Path(bisso.__file__).with_name("confronto.js")
T = "il rischio è che la nuova architettura con centra l'accesso alla rete su un solo nodo. le penali non possono superare il 2% del canone"


def test_normalizza():
    assert normalizza("L’accesso  ALLA RETE\n è pre-\nvisto") == "l'accesso alla rete è previsto"


def test_sellers_refuso():
    q = "concentra l'accesso alla rete su un solo nodo"
    e = sellers(q, T)
    assert abs(e.punteggio - (1 - 1 / len(q))) < 1e-9 and T[e.inizio:e.fine].startswith("con centra")


def test_livelli():
    assert normalizzato("concentra l'accesso alla rete", T).punteggio == 0
    _, ok, _ = confronta("concentra l'accesso alla rete su un solo nodo", T, T, "tollerante")
    assert ok
    assert jaccard("concentra l'accesso alla rete su un solo nodo", T).punteggio > 0.8


def test_ancore_numeriche():
    t = "canone annuo di 42.350 euro"
    assert not ancora_numerica("canone annuo di 42.250 euro", t, 0, len(t))
    assert ancora_numerica("canone annuo di 42.350 euro", t, 0, len(t))
    _, ok, _ = confronta("canone annuo di 42.250 euro", t, t, "tollerante")
    assert not ok
    _, ok, _ = confronta("canone annuo di 42.250 euro", t, t, "tollerante", ancore=False)
    assert ok


def test_ancore_ordine():
    t = "tabella 1 e tabella 3"
    assert not ancora_numerica("tabella 8 e tabella 3", t, 0, len(t))


def test_polarita():
    t = "il fornitore non garantisce il ripristino entro 4 ore"
    assert not ancora_polarita("il fornitore garantisce il ripristino entro 4 ore", t, 0, len(t))
    _, ok, _ = confronta("il fornitore garantisce il ripristino entro 4 ore", t, t, "tollerante")
    assert not ok


@pytest.mark.skipif(shutil.which("node") is None, reason="node non disponibile")
def test_parita_python_js():
    """Le formule della regia (JS) danno gli stessi punteggi e gli stessi vincoli di Python, su casi casuali."""
    rng = random.Random(7)
    parole = "il la di non 4 ore 2% canone ripristino rete nodo accesso 36 mesi entro dati 42.250 senza".split()
    casi = []
    for _ in range(60):
        t = normalizza(" ".join(rng.choice(parole) for _ in range(rng.randint(20, 60))))
        a = rng.randrange(0, max(1, len(t) - 30))
        q = t[a:a + rng.randint(12, 30)]
        q = q[: len(q) // 2] + rng.choice(["", "x", "non ", "7"]) + q[len(q) // 2:]
        casi.append((q.strip() or "x", t))
    codice = JS.read_text(encoding="utf-8").split("if (typeof module")[0].replace("const BISSO_CONFRONTO", "var BISSO_CONFRONTO")
    prog = codice + ";const C=JSON.parse(require('fs').readFileSync(0,'utf8'));console.log(JSON.stringify(C.map(([q,t])=>{" \
        "const s=BISSO_CONFRONTO.sellers(q,t),j=BISSO_CONFRONTO.jaccard(q,t),qn=BISSO_CONFRONTO.normalizza(q);" \
        "return [s.punteggio,j.punteggio,BISSO_CONFRONTO.ancora(qn,t,s.inizio,s.fine)]})))"
    out = json.loads(subprocess.run(["node", "-e", prog], input=json.dumps(casi), capture_output=True, text=True, encoding="utf-8", errors="replace", check=True).stdout)
    for (q, t), (ps, pj, anc) in zip(casi, out):
        es = sellers(q, t)
        assert abs(es.punteggio - ps) < 1e-9, (q, t)
        assert abs(jaccard(q, t).punteggio - pj) < 1e-9, (q, t)
        qn = normalizza(q)
        assert (ancora_numerica(qn, t, es.inizio, es.fine) and ancora_polarita(qn, t, es.inizio, es.fine)) == anc, (q, t)
