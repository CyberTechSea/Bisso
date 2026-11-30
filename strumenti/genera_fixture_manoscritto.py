"""Genera la cache di fonti SINTETICA per l'esempio del manoscritto fittizio, così la demo gira offline.

I DOI usano il prefisso di prova 10.5555 e le risposte imitano il formato dell'API REST di Crossref.
Nessuna di queste risposte proviene da Crossref: sono dati di prova dichiarati.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bisso.fonti import Fonti  # noqa: E402

CARTELLA = Path(__file__).resolve().parents[1] / "esempi" / "manoscritto-fittizio" / "cache_fonti"


class R:
    def __init__(self, code, data):
        self.status_code, self._d, self.url = code, data, ""
        self.headers = {"content-type": "application/json"}

    def json(self):
        return self._d


def opera(titolo, anno):
    return R(200, {"message": {"title": [titolo], "issued": {"date-parts": [[anno]]}, "container-title": ["Rivista fittizia"]}})


RISPOSTE = {
    "https://api.crossref.org/works/10.5555/bisso.demo.001": opera("Studio fittizio di riferimento", 2019),
    "https://api.crossref.org/works/10.5555/bisso.demo.002": opera("Studio fittizio ritrattato", 2021),
    "https://api.crossref.org/works/10.5555/bisso.demo.404": R(404, None),
}
NOTIFICHE = {
    "10.5555/bisso.demo.002": [{"DOI": "10.5555/bisso.demo.002r", "update-to": [
        {"DOI": "10.5555/bisso.demo.002", "type": "retraction", "source": "retraction-watch"}]}],
}


def finto_get(url, params=None, timeout=None):
    if url == "https://api.crossref.org/works":
        doi = params["filter"].split(":", 1)[1]
        return R(200, {"message": {"items": NOTIFICHE.get(doi, [])}})
    return RISPOSTE[url]


if __name__ == "__main__":
    CARTELLA.mkdir(parents=True, exist_ok=True)
    f = Fonti(cache=CARTELLA)
    f.s.get = finto_get
    for d in ("10.5555/bisso.demo.001", "10.5555/bisso.demo.002", "10.5555/bisso.demo.404"):
        print(d, f.doi(d))
    (CARTELLA / "LEGGIMI.txt").write_text(
        "Risposte SINTETICHE generate da strumenti/genera_fixture_manoscritto.py per la demo offline.\n"
        "Non provengono da Crossref. I DOI usano il prefisso di prova 10.5555.\n", encoding="utf-8")
