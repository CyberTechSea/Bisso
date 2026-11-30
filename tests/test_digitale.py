"""Digitale, cyber e IA: rilevatore «digitale», catalogo norme esteso, modelli per RTD, CISO e referente IA.
Testi sintetici: nessun dato reale."""
import json
from importlib import import_module
from pathlib import Path

from bisso import libreria, scheletro
from bisso.ingest import Documento

digitale, norme = (import_module(f"bisso.rilevatori.{m}") for m in ("digitale", "norme"))

SBAGLIATO = """Procedura di gestione degli incidenti informatici della Stazione, adottata il 20 novembre 2026.
Ai sensi del d.lgs. 65/2018 e della determinazione ACN n. 164179 del 14 aprile 2025, il referente CSIRT invia la pre-notifica al CSIRT Italia entro 48 ore dalla conoscenza dell'incidente e la notifica completa entro 96 ore.
La relazione finale è trasmessa entro 60 giorni. Gli interventi risolutivi segnalati dall'ACN sono adottati entro 30 giorni.
In coerenza con il Piano triennale per l'informatica nella PA 2022-2024 e con il Piano triennale per l'informatica 2024-2026, aggiornamento 2025.
Il RTD pubblica la dichiarazione di accessibilità entro il 31 marzo e gli obiettivi di accessibilità entro il 23 settembre.
Si applicano la legge 138/2024, il d.lgs. 82/2021 e, secondo quanto previsto dalla bozza delle linee guida AgID sull'IA in consultazione, la determinazione AgID n. 17/2025.
In caso di violazione di dati personali la notifica al Garante avviene entro 72 ore ai sensi dell'art. 33 GDPR."""

GIUSTO = """Procedura adottata il 20 novembre 2026. Ai sensi del d.lgs. 138/2024, della legge 90/2024 e della determinazione ACN n. 379907/2025,
il referente invia la pre-notifica entro 24 ore dalla conoscenza dell'incidente e la notifica completa entro 72 ore; la relazione finale entro un mese.
Il RTD pubblica la dichiarazione di accessibilità entro il 23 settembre e gli obiettivi di accessibilità entro il 31 marzo, nel quadro del Piano triennale per l'informatica 2024-2026, aggiornamento 2026, e delle Linee guida AgID (determinazione n. 169 del 9 novembre 2026).
Nel 2023, in vigenza del d.lgs. 65/2018, la Stazione non era operatore di servizi essenziali."""

STORICO = """Relazione del 10 marzo 2025. Ai sensi della determinazione ACN n. 164179 del 14 aprile 2025 e del Piano triennale
per l'informatica 2024-2026, aggiornamento 2025, la Stazione ha avviato la gap analysis."""


def doc(i, t):
    return Documento(i, i, Path(f"{i}.md"), [t])


def _tutti(t):
    D = {"x": doc("x", t)}
    return digitale.rileva(D) + norme.rileva(D)


def test_errori_seminati_tutti_trovati():
    r = _tutti(SBAGLIATO)
    titoli = " | ".join(x.titolo for x in r)
    for atteso in ("164179/2025 superata", "17/2025 superata", "non sono più una bozza", "2022-2024 superato",
                   "aggiornamento 2025 superato", "«entro il 31 marzo»", "«entro il 23 settembre»", "48 ore", "96 ore",
                   "entro 60 giorni", "entro 30 giorni", "65/2018 richiamato", "«legge 138/2024»", "«d.lgs. 82/2021»"):
        assert atteso in titoli, atteso
    assert not any("Garante" in c.testo for x in r for c in x.citazioni)     # il termine GDPR non è un termine NIS
    assert all(x.citazioni for x in r)


def test_testo_corretto_nessun_rilievo():
    assert _tutti(GIUSTO) == []


def test_atto_anteriore_alla_sostituzione_non_si_segnala():
    # la data del documento è anteriore al 15 gennaio 2026 e all'aggiornamento 2026 del Piano: tutto in regola
    assert digitale.rileva({"x": doc("x", STORICO)}) == []


def test_catalogo_ha_fonti_e_ruoli():
    kb = json.loads((Path(digitale.__file__).parent.parent / "dati" / "atti_digitale.json").read_text(encoding="utf-8"))
    for k, v in kb["determinazioni"].items():
        assert v["fonte"].startswith("https://"), k
        assert set(v["ruoli"]) <= {"rtd", "ciso", "ia"}, k
        if v.get("sostituita_da"):
            assert v["sostituita_da"] in kb["determinazioni"], k
    for v in kb["scadenze"] + kb["termini_orari"] + kb["termini_giorni"]:
        assert v["fonte"].startswith("https://")
    n = json.loads((Path(norme.__file__).parent.parent / "dati" / "norme_it.json").read_text(encoding="utf-8"))
    for k in ("dlgs:138/2024", "legge:90/2024", "legge:132/2025", "dlgs:82/2005", "legge:4/2004", "dlgs:106/2018"):
        assert k in n and n[k].get("ruoli"), k
    for errato, giusti in n["_confusioni"].items():
        if not errato.startswith("_"):
            assert errato not in n and all(g in n for g in giusti), errato


def _testo(titoli):
    corpo = "\n".join(["Il paragrafo descrive misure, responsabili e tempi di attuazione previsti dall'ente."] * 3)
    return "DOCUMENTO\n\n" + "\n\n".join(f"{t}\n{corpo}" for t in titoli)


def test_modelli_per_ruolo_riconoscono_le_sezioni():
    casi = {
        "nis2-misure-base": ["1. GOVERN (GV)", "2. IDENTIFY (ID)", "3. PROTECT (PR)", "4. DETECT (DE)", "5. RESPOND (RS)",
                             "6. RECOVER (RC)"],
        "ia-strategia-pa": ["STRATEGIA", "ANALISI DEL CONTESTO", "CASI D'USO", "GOVERNANCE", "GESTIONE DEL RISCHIO",
                            "VALUTAZIONE D'IMPATTO", "MONITORAGGIO E VALUTAZIONE"],
        "accessibilita-dichiarazione": ["Stato di conformità", "Contenuti non accessibili",
                                        "Redazione della dichiarazione di accessibilità", "Feedback e recapiti",
                                        "Procedura di attuazione"],
    }
    for mid, titoli in casi.items():
        m = libreria.elenco()[mid]
        assert m["categoria"] == "digitale" and m["ruoli"] and not libreria.valida(m)
        sk = scheletro.estrai("x", _testo(titoli), libreria.gruppo(mid))
        assert len(sk.sezioni) == len(titoli), (mid, [s.omologo for s in sk.sezioni])
