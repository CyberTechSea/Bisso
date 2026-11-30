from bisso.fonti import Fonti


class R:
    def __init__(self, code, data):
        self.status_code, self._d, self.url = code, data, "u"
        self.headers = {"content-type": "application/json"}

    def json(self):
        return self._d


def test_crossref_ritrattazione_e_cache(tmp_path, monkeypatch):
    f = Fonti(cache=tmp_path, email="x@y.it")
    risposte = {
        "https://api.crossref.org/works/10.1/abc": R(200, {"message": {"title": ["T"], "issued": {"date-parts": [[2020]]}}}),
        "https://api.crossref.org/works": R(200, {"message": {"items": [{"DOI": "10.1/n", "update-to": [
            {"DOI": "10.1/ABC", "type": "retraction", "source": "retraction-watch"}]}]}}),
    }
    monkeypatch.setattr(f.s, "get", lambda url, params=None, timeout=None: risposte[url])
    r = f.doi("10.1/abc")
    assert r["esiste"] and r["anno"] == 2020 and r["ritrattato"]
    assert Fonti(cache=tmp_path, offline=True).doi("10.1/abc")["ritrattato"]   # dalla cache, senza rete
    assert "x@y.it" not in "".join(p.read_text(encoding="utf-8") for p in tmp_path.glob("*.json"))   # credenziali fuori dalla cache


def test_worms(tmp_path, monkeypatch):
    f = Fonti(cache=tmp_path)
    monkeypatch.setattr(f.s, "get", lambda url, params=None, timeout=None: R(200, [{"status": "unaccepted", "valid_name": "Ericaria amentacea", "AphiaID": 1}]))
    r = f.worms("Cystoseira amentacea")
    assert r["stato"] == "unaccepted" and r["valido"] == "Ericaria amentacea"
