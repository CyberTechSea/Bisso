"""Sentinella con una rete finta: lettura delle sorgenti, filtri, cortesia verso i siti, report che rigioca."""
import json
from datetime import date, timedelta

import pytest

from bisso import sentinella, trace
from bisso.sentinella import Rete, leggi_pvl, leggi_rss, scansiona

OGGI = date.today()
RFC = OGGI.strftime("%a, %d %b %Y 10:00:00 GMT")

GU = f"""<?xml version="1.0"?><rss version="2.0" xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel>
<title>Gazzetta Ufficiale - Serie Generale</title>
<item><title>DECRETO LEGISLATIVO {OGGI.day} novembre {OGGI.year}, n.230</title><link>http://www.gazzettaufficiale.it/eli/id/x1/SG</link>
<pubDate>{RFC}</pubDate><content:encoded>Disposizioni integrative e correttive al decreto legislativo 31 marzo 2023, n. 36, recante codice dei contratti pubblici.</content:encoded></item>
<item><title>MINISTERO DELL'AGRICOLTURA - DECRETO 10 novembre {OGGI.year}</title><link>http://www.gazzettaufficiale.it/eli/id/x2/SG</link>
<pubDate>{RFC}</pubDate><content:encoded>Aggiornamento del registro nazionale delle varieta' di specie agrarie.</content:encoded></item>
</channel></rss>"""

CSIRT = f"""<?xml version="1.0"?><rss version="2.0"><channel><title>CSIRT</title>
<item><title>Vulnerabilità critica in Drupal core (AL01/CSIRT-ITA)</title><link>https://www.acn.gov.it/a1</link><pubDate>{RFC}</pubDate>
<description>Rilevata vulnerabilità CVE-2026-1234 sfruttata in rete.</description></item></channel></rss>"""


def _pdf_disciplinare():
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")
    import io
    from test_requisiti import SBAGLIATO
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    y = 800
    import textwrap
    for r in SBAGLIATO.splitlines():
        for pezzo in textwrap.wrap(r, 95) or [""]:
            c.drawString(40, y, pezzo)
            y -= 14
    c.save()
    return buf.getvalue()


class Risp:
    def __init__(self, stato, testo="", tipo="text/xml", contenuto=None):
        self.status_code, self.text, self.headers = stato, testo, {"content-type": tipo}
        self.content = contenuto if contenuto is not None else testo.encode()


class Sessione:
    def __init__(self, mappa):
        self.mappa, self.headers, self.chiamate = mappa, {}, []

    def get(self, url, params=None, timeout=None):
        self.chiamate.append(url)
        for k, v in self.mappa.items():
            if k in url:
                return v() if callable(v) else v
        return Risp(404, "")


def _rete(tmp_path, mappa):
    r = Rete(tmp_path / "cache", sessione=Sessione(mappa))
    r.dormi = lambda s: None
    return r


def test_leggi_rss_e_pvl():
    v = leggi_rss(GU)
    assert len(v) == 2 and v[0]["data"] == OGGI.isoformat() and "36" in v[0]["testo"]
    voci, tot = leggi_pvl({"content": [{"cig": "B237C95736", "oggetto": "Servizio di igiene urbana",
                                        "denominazione_amministrazione": "Comune di X",
                                        "documenti_di_gara_link": "https://sa.example/d.pdf",
                                        "data_pubblicazione": "02/04/2025"}], "totalElements": 1})
    assert tot == 1 and voci[0]["emittente"] == "Comune di X" and voci[0]["data"] == "2025-04-02"


def test_scansione_filtri_catalogo_inventario(tmp_path):
    mappa = {"robots.txt": Risp(404), "rss/SG": Risp(200, GU), "feedrss": Risp(200, CSIRT)}
    eventi = []
    togli = trace.ascolta(eventi.append)
    try:
        es = scansiona({"sorgenti": ["gu_sg", "csirt"], "_inventario": ["Drupal", "Moodle"],
                        "memoria": str(tmp_path / "viste.json")}, _rete(tmp_path, mappa))
    finally:
        togli()
    gu = [v for v in es.voci if v["sorgente"] == "gu_sg"]
    assert any(c["chiave"] == "dlgs:36/2023" for c in gu[0]["catalogo"]) and "contratti" in gu[0]["temi"]
    assert gu[0]["modifica"] and not gu[1]["pertinente"]                                   # le varietà agrarie non riguardano nessuno
    cs = [v for v in es.voci if v["sorgente"] == "csirt"][0]
    assert cs["inventario"] == ["Drupal"] and "vulnerabilita" in cs["temi"]
    tipi = {e["tipo"] for e in eventi}
    assert {"sentinella_avvio", "sentinella_voce", "sentinella_rete", "sentinella_fine"} <= tipi
    # seconda scansione: le stesse voci non sono più nuove, e i feed vengono dalla cache
    es2 = scansiona({"sorgenti": ["gu_sg", "csirt"], "memoria": str(tmp_path / "viste.json")}, _rete(tmp_path, mappa))
    assert not any(v["nuova"] for v in es2.voci)


def test_cortesia_429_ferma_il_sito(tmp_path):
    r = _rete(tmp_path, {"robots.txt": Risp(404), "rss/SG": Risp(429, "troppe")})
    assert r.get("gu_sg", "https://www.gazzettaufficiale.it/rss/SG")["stato"] == 429
    h = r.host["www.gazzettaufficiale.it"]
    assert h.fermo and r.get("gu_sg", "https://www.gazzettaufficiale.it/rss/S5")["stato"] == "fermo"


def test_captcha_non_si_aggira(tmp_path):
    pag = "<html><div class='g-recaptcha'></div></html>"
    r = _rete(tmp_path, {"robots.txt": Risp(404), "portale": Risp(200, pag, "text/html")})
    assert r.get("x", "https://portale.example/gara")["stato"] == "captcha"
    assert "captcha" in r.host["portale.example"].fermo


def test_robots_rispettato(tmp_path):
    r = _rete(tmp_path, {"robots.txt": Risp(200, "User-agent: *\nDisallow: /"), "rss": Risp(200, GU)})
    assert r.get("gu_sg", "https://www.gazzettaufficiale.it/rss/SG")["stato"] == "robots"


def test_tetto_richieste(tmp_path):
    r = _rete(tmp_path, {"robots.txt": Risp(404), "example": Risp(200, "<rss/>")})
    for i in range(3):
        r.get("x", f"https://a.example/{i}", massimo=3)
    assert r.get("x", "https://a.example/9", massimo=3)["stato"] == "fermo"


def test_disciplinare_pdf_analizzato(tmp_path, monkeypatch):
    pdf = _pdf_disciplinare()
    giorno = (OGGI - timedelta(days=1)).strftime("%d/%m/%Y")
    pvl = json.dumps({"content": [{"cig": "ABC1234567", "oggetto": "Servizio di igiene urbana",
                                   "denominazione_amministrazione": "Comune di Prova",
                                   "documenti_di_gara_link": "https://sa.example/disciplinare.pdf",
                                   "data_pubblicazione": giorno},
                                  {"cig": "ZZZ1234567", "oggetto": "Fornitura arredi",
                                   "denominazione_amministrazione": "Comune di Altrove",
                                   "documenti_di_gara_link": "https://portale.example/gara/1",
                                   "data_pubblicazione": giorno}]})
    mappa = {"robots.txt": Risp(404), "avvisi-full-text": Risp(200, pvl, "application/json"),
             "disciplinare.pdf": Risp(200, "", "application/pdf", pdf),
             "portale.example": Risp(200, "<html>elenco documenti</html>", "text/html")}
    es = scansiona({"sorgenti": ["anac_pvl"], "memoria": str(tmp_path / "v.json")}, _rete(tmp_path, mappa))
    assert len(es.voci) == 2
    assert {c["regola"] for c in es.clausole} >= {"R1", "R4"}
    assert all(c["ente"] == "Comune di Prova" for c in es.clausole)


def test_report_rigioca(tmp_path):
    mappa = {"robots.txt": Risp(404), "rss/SG": Risp(200, GU)}
    eventi = []
    togli = trace.ascolta(lambda e: eventi.append({**e, "t_us": len(eventi) * 1000.0}))
    try:
        es = scansiona({"sorgenti": ["gu_sg"], "memoria": str(tmp_path / "v.json")}, _rete(tmp_path, mappa))
    finally:
        togli()
    f = sentinella.salva(es, tmp_path / "out", eventi)
    html = f.read_text(encoding="utf-8")
    assert "sentinella_voce" in html and "const EVENTI=[" in html and "</script></body>" in html
    assert json.loads((tmp_path / "out" / "esito.json").read_text(encoding="utf-8"))["voci"]


def test_app_sentinella_offline(tmp_path, monkeypatch):
    """La pagina dal vivo e l'avvio di una scansione dall'applicazione (solo cache: nessuna rete)."""
    import threading
    import urllib.request
    from bisso import app
    monkeypatch.setattr(app, "SENTINELLA", tmp_path / "sent")
    srv = app.server(0, cartella=tmp_path / "casi")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    try:
        assert "LIVE=true" in urllib.request.urlopen(base + "/sentinella").read().decode()
        req = urllib.request.Request(base + "/sentinella/avvia", data=json.dumps({"offline": True}).encode(), method="POST")
        j = json.loads(urllib.request.urlopen(req).read())
        assert "replay" in urllib.request.urlopen(base + j["report"]).read().decode()
    finally:
        srv.shutdown()


def test_pvl_forma_reale():
    """Forma vista il 29/11/2026: campi annidati in templates → sections → fields/items, token di paginazione."""
    a = {"codiceScheda": "AD3", "tipologia": "AFFIDAMENTI_DIRETTI_SOTTO_SOGLIA",
         "dataPubblicazione": "2026-11-26T07:00:00.771+00:00", "idAvviso": "f177",
         "templates": [{"template": {"metadata": {"titolo": None, "descrizione": "Acquisto di un carrello"},
                        "sections": [{"name": "SEZ. A", "fields": {"soggetti_sa": [{"denominazione_amministrazione": "ENTE X"}]}},
                                     {"name": "SEZ. B", "fields": {"documenti_di_gara_link": "https://p.example/g/1"}},
                                     {"name": "SEZ. C", "items": [{"cig": "BDF6B032C0", "descrizione": "Acquisto di un carrello"}]}]}}],
         "scoreDetails": {"description": "denominazione_amministrazione"}}
    voci, tot = leggi_pvl({"content": [a], "count": 1, "firstPaginationToken": "x"})
    v = voci[0]
    assert (v["emittente"], v["cig"], v["link"], v["data"], v["id"]) == ("ENTE X", "BDF6B032C0", "https://p.example/g/1",
                                                                          "2026-11-26", "f177")
    assert v["titolo"].startswith("Acquisto di un carrello (affidamenti diretti") and tot == 1


KEV = json.dumps({"vulnerabilities": [
    {"cveID": "CVE-2026-1", "vendorProject": "OSGeo", "product": "GeoServer", "vulnerabilityName": "XML Injection",
     "dateAdded": OGGI.isoformat(), "dueDate": "", "shortDescription": "XML injection", "knownRansomwareCampaignUse": "Known"},
    {"cveID": "CVE-2019-2", "vendorProject": "X", "product": "Y", "vulnerabilityName": "vecchia",
     "dateAdded": "2019-01-01", "shortDescription": ""}]})


def test_kev_e_notizie(tmp_path):
    from bisso import osservatorio
    mappa = {"robots.txt": Risp(404), "known_exploited": Risp(200, KEV, "application/json"), "feedrss": Risp(200, CSIRT)}
    es = scansiona({"sorgenti": ["cisa_kev"], "_inventario": ["GeoServer"], "memoria": str(tmp_path / "v.json")},
                   _rete(tmp_path, mappa))
    assert [v["id"] for v in es.voci] == ["CVE-2026-1"] and es.voci[0]["inventario"] == ["GeoServer"]
    n = osservatorio.notizie(_rete(tmp_path, mappa), ["GeoServer"])
    assert n[0]["inventario"] == ["GeoServer"] and n[0]["ransomware"] and any("Drupal" in v["titolo"] for v in n)


def test_contatori_rete():
    from bisso import osservatorio
    c = osservatorio.contatori()
    assert c["origine"] and (c["rx"] is None or c["rx"] >= 0)


def test_satelliti_rispettano_le_due_ore(tmp_path):
    from bisso import osservatorio
    gp = json.dumps([{"EPOCH": "2026-11-28T16:02:22.069536", "MEAN_MOTION": 15.7, "ECCENTRICITY": 0.0003,
                      "INCLINATION": 53.1, "RA_OF_ASC_NODE": 346.7, "ARG_OF_PERICENTER": 35.0, "MEAN_ANOMALY": 325.1}])
    r = _rete(tmp_path, {"robots.txt": Risp(404), "celestrak": Risp(200, gp, "application/json")})
    assert len(osservatorio.satelliti(r)["el"]) == 1
    chiamate = len(r.s.chiamate)
    osservatorio.satelliti(r)                                     # seconda volta: dalla cache
    assert len(r.s.chiamate) == chiamate


def test_cloudflare_radar(tmp_path, monkeypatch):
    from bisso import cloudflare
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN", raising=False)
    monkeypatch.setattr(cloudflare.Path, "home", lambda: tmp_path)
    assert cloudflare.radar(tmp_path)["errore"] == "token"
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "finto")

    class S:
        n = 0

        def get(self, url, params=None, headers=None, timeout=None):
            S.n += 1
            assert headers["Authorization"] == "Bearer finto"
            if "netflows" in url:
                d = {"result": {"serie_0": {"timestamps": ["a", "b"], "values": ["0.5", "0.7"]}}}
            else:
                d = {"result": {"top_0": [{"originCountryAlpha2": "DE", "originCountryName": "Germany",
                                           "targetCountryAlpha2": "IT", "value": "12.5"}]}}
            return type("R", (), {"status_code": 200, "json": lambda self: d, "text": ""})()
    r = cloudflare.radar(tmp_path, sessione=S())
    assert r["traffico"]["v"] == [0.5, 0.7] and r["attacchi"][0]["da"] == "DE" and r["attacchi"][0]["lat"]
    cloudflare.radar(tmp_path, sessione=S())
    assert S.n == 2                                               # la seconda volta tutto dalla cache
    assert "finto" not in json.dumps(r)


def test_testi_modificabili(tmp_path, monkeypatch):
    from bisso import sentinella_pagina as sp
    monkeypatch.setattr(sp.json, "loads", sp.json.loads)
    import pathlib
    monkeypatch.setattr(pathlib.Path, "home", lambda: tmp_path)
    (tmp_path / ".bisso").mkdir()
    (tmp_path / ".bisso" / "sentinella_testi.json").write_text(
        json.dumps({"titolo_globo": "Terra <vista>", "chiave_inesistente": "x", "pulsante_avvia": "Vai, l'avvio"}),
        encoding="utf-8")
    h = sp.pagina(live=True)
    assert "Terra &lt;vista&gt;" in h and "Vai, l&#x27;avvio" in h and "{{t:" not in h


def test_motivo_polso():
    from bisso.osservatorio import _motivo
    assert _motivo(Exception("certificate verify failed: unable to get local issuer certificate")) == "catena TLS incompleta"
    assert _motivo(Exception("Hostname mismatch, certificate is not valid")) == "certificato con nome sbagliato"
