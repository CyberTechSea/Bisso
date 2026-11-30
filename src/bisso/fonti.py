"""Connettori a fonti aperte. Verso l'esterno escono solo identificativi (DOI, URI, nomi di specie), mai il testo.

Ogni risposta finisce in una cache locale con la data di consultazione: un'analisi resta ripetibile anche
se la fonte cambia, e con --offline si lavora solo dalla cache.

Nota: scritti sui formati documentati delle API; da provare dal vivo su una rete che le raggiunga.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

import requests

from . import trace


class Fonti:
    def __init__(self, cache="cache_fonti", email="", offline=False, openalex_key="", timeout=15):
        self.cache = Path(cache)
        self.cache.mkdir(parents=True, exist_ok=True)
        self.email, self.offline, self.openalex_key, self.timeout = email, offline, openalex_key, timeout
        self.consultazioni: list[dict] = []   # ogni controllo esterno, positivo o negativo, per il report
        self.s = requests.Session()
        self.s.headers["User-Agent"] = f"BISSO/0.3 (mailto:{email})" if email else "BISSO/0.3"

    # ------------------------------------------------------------ infrastruttura
    def _get(self, fonte: str, url: str, params: dict | None = None, json_out=True):
        pk = {k: v for k, v in (params or {}).items() if k not in ("mailto", "api_key")}  # credenziali fuori dalla chiave
        chiave = hashlib.sha256((url + json.dumps(pk, sort_keys=True)).encode()).hexdigest()[:24]
        f = self.cache / f"{fonte}-{chiave}.json"
        t0 = time.perf_counter()
        if f.exists():
            rec = json.loads(f.read_text(encoding="utf-8"))
            trace.evento("fonte", fonte=fonte, url=url, stato=rec["stato"], cache=True, consultata=rec["consultata"],
                         us=round((time.perf_counter() - t0) * 1e6, 1))
            return rec
        if self.offline:
            trace.evento("fonte", fonte=fonte, url=url, stato="offline", cache=False)
            return {"stato": "offline", "dati": None}
        try:
            r = self.s.get(url, params=params, timeout=self.timeout)
            dati = (r.json() if json_out and r.headers.get("content-type", "").startswith("application/json") else None)
            rec = {"stato": r.status_code, "url": url, "parametri": pk, "dati": dati,
                   "consultata": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        except requests.RequestException as e:
            rec = {"stato": "errore", "errore": str(e)[:200], "dati": None,
                   "consultata": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if rec["stato"] == 200 or rec["stato"] == 404:
            f.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        trace.evento("fonte", fonte=fonte, url=url, stato=rec["stato"], cache=False, consultata=rec.get("consultata"),
                     us=round((time.perf_counter() - t0) * 1e6, 1))
        return rec

    def registra(self, fonte: str, identificativo: str, esito: str, stato: str, doc: str = "", url: str = "",
                 consultata: str = "", via: str = "", dettaglio: str = "") -> dict:
        """stato: conforme | difforme | non trovato | non consultata. Finisce nel report e nella traccia."""
        x = {"fonte": fonte, "identificativo": identificativo, "esito": esito, "stato": stato, "doc": doc, "url": url,
             "consultata": consultata or "", "via": via or "", "dettaglio": dettaglio}
        self.consultazioni.append(x)
        trace.evento("consultazione", **x)
        return x

    # ------------------------------------------------------------ cache normalizzata
    def _chiave(self, fonte: str, url: str, params: dict | None) -> Path:
        pk = {k: v for k, v in (params or {}).items() if k not in ("mailto", "api_key")}
        h = hashlib.sha256((url + json.dumps(pk, sort_keys=True)).encode()).hexdigest()[:24]
        return self.cache / f"{fonte}-{h}.json"

    def importa(self, fonte: str, url: str, params: dict | None, dati, consultata: str, via: str) -> Path:
        """Scrive in cache una risposta ottenuta per altra via (browser, altra rete), con data e provenienza.

        Serve quando la macchina che analizza non raggiunge la fonte: la risposta va comunque registrata
        con lo stesso indirizzo e gli stessi parametri che userebbe BISSO, così l'analisi resta ripetibile.
        """
        f = self._chiave(fonte, url, params)
        f.write_text(json.dumps({"stato": 200, "url": url, "parametri": params or {}, "dati": dati,
                                 "consultata": consultata, "via": via, "normalizzato": True},
                                ensure_ascii=False), encoding="utf-8")
        return f

    def _norm(self, fonte: str, url: str, params: dict | None, analizza):
        """Come _get, ma in cache finisce la forma normalizzata (analizza(json grezzo) -> dati)."""
        f = self._chiave(fonte, url, params)
        if f.exists():
            rec = json.loads(f.read_text(encoding="utf-8"))
            trace.evento("fonte", fonte=fonte, url=url, stato=rec["stato"], cache=True, consultata=rec.get("consultata"),
                         via=rec.get("via", "api"))
            return rec
        if self.offline:
            trace.evento("fonte", fonte=fonte, url=url, stato="offline", cache=False)
            return {"stato": "offline", "dati": None}
        t0 = time.perf_counter()
        try:
            r = self.s.get(url, params=params, timeout=self.timeout)
            rec = {"stato": r.status_code, "url": url, "parametri": params or {},
                   "dati": analizza(r.json()) if r.status_code == 200 else None, "via": "api", "normalizzato": True,
                   "consultata": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        except (requests.RequestException, ValueError) as e:
            rec = {"stato": "errore", "errore": str(e)[:200], "dati": None,
                   "consultata": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if rec["stato"] == 200:
            f.write_text(json.dumps(rec, ensure_ascii=False), encoding="utf-8")
        trace.evento("fonte", fonte=fonte, url=url, stato=rec["stato"], cache=False, consultata=rec.get("consultata"),
                     us=round((time.perf_counter() - t0) * 1e6, 1))
        return rec

    def _mail(self, p=None):
        p = dict(p or {})
        if self.email:
            p["mailto"] = self.email
        return p

    # ------------------------------------------------------------ bibliografia
    def doi(self, doi: str) -> dict:
        """Crossref: il DOI esiste? Titolo, anno, rivista; notifiche che lo aggiornano (ritrattazioni ecc.)."""
        doi = doi.strip().lower().removeprefix("https://doi.org/")
        r = self._get("crossref", f"https://api.crossref.org/works/{urllib.parse.quote(doi)}", self._mail())
        out = {"doi": doi, "esiste": r["stato"] == 200, "stato": r["stato"], "consultata": r.get("consultata")}
        if r.get("dati"):
            m = r["dati"]["message"]
            out.update(titolo=(m.get("title") or [""])[0], anno=(m.get("issued", {}).get("date-parts") or [[None]])[0][0],
                       rivista=(m.get("container-title") or [""])[0])
            out["aggiornamenti"] = [{"tipo": u.get("type"), "doi": u.get("DOI"), "fonte": u.get("source")}
                                    for u in m.get("updated-by", [])]
        # notifiche che dichiarano di aggiornare questo DOI (filtro "updates")
        n = self._get("crossref", "https://api.crossref.org/works", self._mail({"filter": f"updates:{doi}", "rows": 20}))
        if n.get("dati"):
            for it in n["dati"]["message"].get("items", []):
                for u in it.get("update-to", []):
                    if u.get("DOI", "").lower() == doi:
                        out.setdefault("aggiornamenti", []).append(
                            {"tipo": u.get("type"), "doi": it.get("DOI"), "fonte": u.get("source")})
        tipi = {a["tipo"] for a in out.get("aggiornamenti", [])}
        out["ritrattato"] = "retraction" in tipi
        out["preoccupazione"] = "expression_of_concern" in tipi
        return out

    def openalex(self, doi: str) -> dict:
        """OpenAlex: citazioni, lavori collegati. is_retracted è solo sì/no: la natura viene da Crossref."""
        p = {"api_key": self.openalex_key} if self.openalex_key else {}
        r = self._get("openalex", f"https://api.openalex.org/works/doi:{doi}", self._mail(p))
        d = r.get("dati") or {}
        return {"doi": doi, "trovato": r["stato"] == 200, "citato_da": d.get("cited_by_count"),
                "ritrattato": d.get("is_retracted"), "simili": d.get("related_works", [])[:10],
                "titolo": d.get("display_name")}

    def europepmc(self, query: str, n=5) -> list[dict]:
        r = self._get("europepmc", "https://www.ebi.ac.uk/europepmc/webservices/rest/search",
                      {"query": query, "format": "json", "pageSize": n, "resultType": "core"})
        res = ((r.get("dati") or {}).get("resultList") or {}).get("result", [])
        return [{"titolo": x.get("title"), "doi": x.get("doi"), "anno": x.get("pubYear"),
                 "abstract": x.get("abstractText", "")} for x in res]

    # ------------------------------------------------------------ norme
    def normattiva(self, eli_url: str) -> dict:
        """Risolve un URI ELI di Normattiva (es. https://www.normattiva.it/eli/id/2024/09/04/24G00155/CONSOLIDATED)."""
        r = self._get("normattiva", eli_url, json_out=False)
        return {"uri": eli_url, "risolto": r["stato"] == 200, "stato": r["stato"]}

    def eurlex(self, celex: str, lingua="IT") -> dict:
        url = f"https://eur-lex.europa.eu/legal-content/{lingua}/TXT/?uri=CELEX:{celex}"
        r = self._get("eurlex", url, json_out=False)
        return {"celex": celex, "risolto": r["stato"] == 200, "stato": r["stato"], "url": url}

    SPARQL_UE = "https://publications.europa.eu/webapi/rdf/sparql"

    # ------------------------------------------------------------ cache per voce (atti, nomi, DOI)
    def _voce_file(self, fonte: str, voce: str) -> Path:
        return self.cache / f"{fonte}-voce-{hashlib.sha256(voce.encode()).hexdigest()[:20]}.json"

    def registra_voce(self, fonte: str, voce: str, dati, url: str, consultata: str, via: str) -> Path:
        """dati=None registra un'assenza confermata dalla fonte (es. CELEX inesistente)."""
        f = self._voce_file(fonte, voce)
        f.write_text(json.dumps({"voce": voce, "presente": dati is not None, "dati": dati, "url": url,
                                 "consultata": consultata, "via": via}, ensure_ascii=False), encoding="utf-8")
        return f

    def _per_voce(self, fonte: str, voci: list[str], interroga, url: str) -> dict:
        """Prima la cache voce per voce; poi un'unica interrogazione per le voci mancanti.

        interroga(mancanti) -> {voce: dati} (le voci assenti dalla risposta sono assenze confermate).
        Restituisce {"stato", "voci": {voce: {presente, dati, consultata, via}}}.
        """
        out, mancanti = {}, []
        for v in voci:
            f = self._voce_file(fonte, v)
            if f.exists():
                out[v] = json.loads(f.read_text(encoding="utf-8"))
                trace.evento("fonte", fonte=fonte, url=out[v].get("url", url), voce=v, stato=200, cache=True,
                             consultata=out[v]["consultata"], via=out[v].get("via", ""))
            else:
                mancanti.append(v)
        stato = 200
        if mancanti and self.offline:
            stato = "offline"
            trace.evento("fonte", fonte=fonte, url=url, voci=mancanti, stato="offline", cache=False)
        elif mancanti:
            t0 = time.perf_counter()
            quando = datetime.now(timezone.utc).isoformat(timespec="seconds")
            try:
                ris = interroga(mancanti)
                for v in mancanti:
                    self.registra_voce(fonte, v, ris.get(v), url, quando, "api")
                    out[v] = json.loads(self._voce_file(fonte, v).read_text(encoding="utf-8"))
            except (requests.RequestException, ValueError, KeyError) as e:
                stato = "errore"
                trace.evento("fonte", fonte=fonte, url=url, voci=mancanti, stato="errore", errore=str(e)[:200])
            else:
                trace.evento("fonte", fonte=fonte, url=url, voci=mancanti, stato=200, cache=False, consultata=quando,
                             us=round((time.perf_counter() - t0) * 1e6, 1))
        return {"stato": stato if not (mancanti and stato != 200 and not out) else stato, "voci": out,
                "mancanti": [v for v in voci if v not in out]}

    def _sparql(self, q: str) -> dict:
        r = self.s.get(self.SPARQL_UE, params={"query": q, "format": "application/sparql-results+json"}, timeout=self.timeout)
        r.raise_for_status()
        return r.json()

    def eurlex_atti(self, celex: list[str]) -> dict:
        """Cellar (Ufficio delle pubblicazioni UE), endpoint SPARQL: titolo italiano e stato di vigore.

        Un CELEX assente dalla risposta non esiste. Una sola interrogazione per tutti gli atti mancanti in cache.
        """
        def interroga(mancanti):
            q = ("PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> SELECT ?celex ?force ?title WHERE { "
                 "?w cdm:resource_legal_id_celex ?celex . FILTER(str(?celex) IN (" + ",".join(f'"{c}"' for c in mancanti) +
                 ")) OPTIONAL{?w cdm:resource_legal_in-force ?force} ?e cdm:expression_belongs_to_work ?w ; "
                 "cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ITA> ; "
                 "cdm:expression_title ?title }")
            return {b["celex"]["value"]: {"titolo": b["title"]["value"],
                                          "in_vigore": b.get("force", {}).get("value") in ("1", "true")}
                    for b in self._sparql(q)["results"]["bindings"]}
        return self._per_voce("eurlex", sorted(set(celex)), interroga, self.SPARQL_UE)

    def eurlex_stessa_data(self, data_iso: str, prefisso: str) -> dict:
        """Atti UE con la stessa data e lo stesso tipo (es. direttive 1991): candidati per un numero sbagliato."""
        def interroga(voci):
            q = ("PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> SELECT DISTINCT ?celex ?title WHERE { "
                 "?w cdm:resource_legal_id_celex ?celex ; cdm:work_date_document ?d . "
                 f'FILTER(?d = "{data_iso}"^^<http://www.w3.org/2001/XMLSchema#date> && STRSTARTS(str(?celex),"{prefisso}")) '
                 "?e cdm:expression_belongs_to_work ?w ; "
                 "cdm:expression_uses_language <http://publications.europa.eu/resource/authority/language/ITA> ; "
                 "cdm:expression_title ?title }")
            return {voci[0]: {b["celex"]["value"]: b["title"]["value"] for b in self._sparql(q)["results"]["bindings"]}}
        voce = f"{prefisso}@{data_iso}"
        r = self._per_voce("eurlex-data", [voce], interroga, self.SPARQL_UE)
        x = r["voci"].get(voce) or {}
        return {"stato": r["stato"], "atti": x.get("dati") or {}, "consultata": x.get("consultata"), "via": x.get("via")}

    def normattiva_articolo(self, urn: str) -> dict:
        """Testo vigente di un articolo (URN NIR con ~artN). Normattiva non offre un'API JSON stabile: la risposta
        arriva dalla cache (registrata con data e provenienza); dal vivo si controlla solo che l'indirizzo risponda."""
        url = "https://www.normattiva.it/uri-res/N2Ls?" + urn
        def interroga(voci):
            r = self.s.get(url, timeout=self.timeout)
            return {voci[0]: {"rubrica": "", "commi": {}, "solo_esistenza": True}} if r.status_code == 200 else {}
        r = self._per_voce("normattiva", [urn], interroga, url)
        x = r["voci"].get(urn) or {}
        return {"urn": urn, "url": url, "stato": r["stato"] if x else "non consultata", "presente": x.get("presente"),
                "dati": x.get("dati"), "consultata": x.get("consultata"), "via": x.get("via")}

    # ------------------------------------------------------------ taxa
    def worms_molti(self, nomi: list[str]) -> dict:
        """WoRMS, AphiaRecordsByMatchNames (TAXAMATCH): una richiesta per tutti i nomi mancanti in cache.

        Il confronto approssimato restituisce anche i refusi («Corallium rubrium» → Corallium rubrum, phonetic):
        match_type dice se la corrispondenza è esatta o no. I nomi senza corrispondenza non sono taxa marini.
        """
        url = "https://www.marinespecies.org/rest/AphiaRecordsByMatchNames"
        def interroga(mancanti):
            r = self.s.get(url, params={"scientificnames[]": mancanti, "marine_only": "true"}, timeout=self.timeout)
            r.raise_for_status()
            out = {}
            for n, recs in zip(mancanti, r.json()):
                if recs:
                    x = recs[0]
                    out[n] = {k: x.get(k) for k in ("AphiaID", "scientificname", "status", "valid_name", "valid_AphiaID",
                                                    "rank", "family", "match_type")}
            return out
        return self._per_voce("worms", sorted(set(nomi)), interroga, url)

    def crossref_molti(self, dois: list[str]) -> dict:
        url = "https://api.crossref.org/works"
        def interroga(mancanti):
            r = self.s.get(url, params=self._mail({"filter": ",".join(f"doi:{d}" for d in mancanti), "rows": 100,
                                                   "select": "DOI,title,issued,container-title,volume,page,author"}),
                           timeout=self.timeout)
            r.raise_for_status()
            out = {}
            for it in r.json()["message"]["items"]:
                au = (it.get("author") or [{}])[0]
                out[it["DOI"].lower()] = {"anno": ((it.get("issued") or {}).get("date-parts") or [[None]])[0][0],
                                          "rivista": (it.get("container-title") or [""])[0], "volume": it.get("volume", ""),
                                          "pagine": it.get("page", ""), "primo_autore": au.get("family", ""),
                                          "titolo": (it.get("title") or [""])[0]}
            return out
        return self._per_voce("crossref", sorted({d.lower() for d in dois}), interroga, url)

    # ------------------------------------------------------------ (singoli, versione 0.3)
    def worms(self, nome: str) -> dict:
        r = self._get("worms", f"https://www.marinespecies.org/rest/AphiaRecordsByName/{urllib.parse.quote(nome)}",
                      {"like": "false", "marine_only": "true"})
        recs = r.get("dati") or []
        if not recs:
            return {"nome": nome, "trovato": False}
        x = recs[0]
        return {"nome": nome, "trovato": True, "stato": x.get("status"), "valido": x.get("valid_name"),
                "aphia": x.get("AphiaID"), "autore": x.get("authority")}

    def gbif(self, nome: str) -> dict:
        r = self._get("gbif", "https://api.gbif.org/v1/species/match", {"name": nome})
        d = r.get("dati") or {}
        return {"nome": nome, "corrispondenza": d.get("matchType"), "stato": d.get("status"),
                "accettato": d.get("species") or d.get("canonicalName"), "chiave": d.get("usageKey")}

    # ------------------------------------------------------------ storico
    def wayback(self, url: str, data: str = "") -> dict:
        """Versione archiviata più vicina alla data (AAAAMMGG)."""
        r = self._get("wayback", "https://archive.org/wayback/available", {"url": url, "timestamp": data})
        s = ((r.get("dati") or {}).get("archived_snapshots") or {}).get("closest") or {}
        return {"url": url, "trovata": bool(s), "copia": s.get("url"), "data": s.get("timestamp")}
