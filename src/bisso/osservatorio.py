"""Pannelli dal vivo della sentinella: traffico di questo computer, polso dei siti PA, satelliti, notizie.

Tutto è misurato o letto davvero, e ogni pannello dice da dove viene il dato:

  rete       contatori delle interfacce di questo computer (psutil, altrimenti `netstat -ib` su macOS o
             /proc/net/dev su Linux). La rete interna dell'ente non è visibile da qui: servirebbero i contatori
             degli apparati (SNMP o NetFlow).
  polso      tempo di risposta dei siti istituzionali: una richiesta HEAD al minuto per sito, solo mentre la
             pagina è aperta. Non è il loro traffico (che nessuno pubblica): è quanto rispondono adesso.
  satelliti  elementi orbitali medi della costellazione Starlink da CelesTrak, riscaricati al più ogni 2 ore
             (lo chiede CelesTrak). La propagazione nel browser è kepleriana con la deriva secolare J2: errore di
             decine di km, non è SGP4.
  notizie    CSIRT Italia, CERT-AgID e il catalogo CISA delle vulnerabilità sfruttate, dalla stessa cache della
             sentinella; le voci che nominano l'inventario sono marcate.
"""
from __future__ import annotations

import json
import platform
import re
import subprocess
import threading
import time
from pathlib import Path

from . import sentinella

OSS = sentinella.CONFIG["osservatorio"]


# ------------------------------------------------------------------ traffico di questo computer
def contatori() -> dict:
    """Byte ricevuti e inviati da tutte le interfacce (escluso il loopback), con l'origine del dato."""
    t = time.time()
    try:
        import psutil
        c = psutil.net_io_counters(pernic=True)
        rx = sum(v.bytes_recv for k, v in c.items() if not k.startswith("lo"))
        tx = sum(v.bytes_sent for k, v in c.items() if not k.startswith("lo"))
        return {"t": t, "rx": rx, "tx": tx, "origine": "psutil"}
    except ImportError:
        pass
    if platform.system() == "Darwin":
        out = subprocess.run(["netstat", "-ib"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5).stdout.splitlines()
        rx = tx = 0
        visti = set()
        intest = out[0].split() if out else []
        for r in out[1:]:
            c = r.split()
            if len(c) < len(intest) or c[0].startswith("lo") or c[0] in visti or not c[2].startswith("<Link"):
                continue
            visti.add(c[0])
            try:                                  # Name Mtu Network Address Ipkts Ierrs Ibytes Opkts Oerrs Obytes
                rx += int(c[intest.index("Ibytes")])
                tx += int(c[intest.index("Obytes")])
            except (ValueError, IndexError):
                continue
        return {"t": t, "rx": rx, "tx": tx, "origine": "netstat -ib"}
    p = Path("/proc/net/dev")
    if p.exists():
        rx = tx = 0
        for r in p.read_text().splitlines()[2:]:
            nome, dati = r.split(":", 1)
            if nome.strip().startswith("lo"):
                continue
            c = dati.split()
            rx, tx = rx + int(c[0]), tx + int(c[8])
        return {"t": t, "rx": rx, "tx": tx, "origine": "/proc/net/dev"}
    return {"t": t, "rx": None, "tx": None, "origine": "non disponibile"}


# ------------------------------------------------------------------ polso dei siti
def _motivo(e: Exception) -> str:
    """Errore di rete in parole: il sito può rispondere ma avere il certificato configurato male."""
    m = str(e)
    if "local issuer" in m:
        return "catena TLS incompleta"
    if "expired" in m:
        return "certificato scaduto"
    if "Hostname mismatch" in m or "doesn't match" in m:
        return "certificato con nome sbagliato"
    if "self signed" in m or "self-signed" in m:
        return "certificato autofirmato"
    if "SSL" in type(e).__name__ or "SSL" in m:
        return "errore TLS"
    if "Timeout" in type(e).__name__ or "timed out" in m:
        return "nessuna risposta"
    return type(e).__name__


class Polso:
    """Una richiesta HEAD al minuto per sito, in un thread che si ferma da solo se nessuno guarda."""

    def __init__(self, siti=None, ogni_s: float = 60, sessione=None):
        self.siti = siti or OSS["polso"]
        self.ogni = ogni_s
        self.storia: dict[str, list] = {n: [] for n, _ in self.siti}
        self.ultima_richiesta = 0.0
        self._th = None
        self._lock = threading.Lock()
        self.s = sessione

    def _misura(self):
        if self.s is None:
            import requests
            self.s = requests.Session()
            self.s.headers["User-Agent"] = f"BISSO-sentinella/{sentinella.__version__} (polso, 1 richiesta al minuto)"
        for nome, url in self.siti:
            t0 = time.perf_counter()
            try:
                r = self.s.head(url, timeout=8, allow_redirects=True)
                stato = r.status_code
            except Exception as e:
                stato = _motivo(e)
            ms = round((time.perf_counter() - t0) * 1000)
            with self._lock:
                self.storia[nome] = (self.storia[nome] + [{"t": time.time(), "ms": ms, "stato": stato}])[-60:]

    def _giro(self):
        while time.time() - self.ultima_richiesta < 180:
            self._misura()
            time.sleep(self.ogni)
        self._th = None

    def leggi(self) -> list[dict]:
        self.ultima_richiesta = time.time()
        if self._th is None:
            self._th = threading.Thread(target=self._giro, daemon=True)
            self._th.start()
        with self._lock:
            return [{"nome": n, "url": u, "storia": self.storia[n]} for n, u in self.siti]


# ------------------------------------------------------------------ satelliti
def satelliti(rete: sentinella.Rete) -> dict:
    """Elementi medi compatti: [epoca_ms, moto medio giri/giorno, e, i, RAAN, arg. perigeo, anomalia media]."""
    conf = OSS["satelliti"]
    vecchia = rete.validita
    rete.validita = conf.get("validita_h", 2) * 3600
    try:
        r = rete.get("satelliti", conf["url"], intervallo=5, massimo=2)
    finally:
        rete.validita = vecchia
    nota = ""
    if r.get("stato") != 200:
        f = rete._chiave(conf["url"], None)                     # meglio elementi di qualche ora fa che niente
        if f.exists():
            vecchio = json.loads(f.read_text(encoding="utf-8"))
            nota = f"CelesTrak ha risposto {r.get('stato')}: uso gli elementi del {vecchio.get('consultata', '')[:16]}"
            r = vecchio
        else:
            spieg = (" — CelesTrak risponde 403 a chi riscarica gli stessi dati entro 2 ore dallo stesso indirizzo: "
                     "riprova più tardi" if r.get("stato") == 403 else "")
            return {"stato": r.get("stato"), "el": [], "nota": f"satelliti non disponibili ({r.get('stato')}){spieg}"}
    from datetime import datetime, timezone
    el = []
    for g in json.loads(r["testo"]):
        try:
            ep = datetime.fromisoformat(g["EPOCH"]).replace(tzinfo=timezone.utc).timestamp() * 1000
            el.append([round(ep), g["MEAN_MOTION"], g["ECCENTRICITY"], g["INCLINATION"], g["RA_OF_ASC_NODE"],
                       g["ARG_OF_PERICENTER"], g["MEAN_ANOMALY"]])
        except (KeyError, ValueError, TypeError):
            continue
    return {"stato": 200, "el": el, "consultata": r.get("consultata"), "fonte": conf["url"], "nota": nota}


# ------------------------------------------------------------------ notizie
def notizie(rete: sentinella.Rete, inventario: list[str] | None = None, giorni: int = 14) -> list[dict]:
    from datetime import date, timedelta
    inv = inventario or []
    limite = (date.today() - timedelta(days=giorni)).isoformat()
    out = []
    for s in sentinella.CONFIG["sorgenti"]:
        if s["id"] not in OSS["notizie"]:
            continue
        r = rete.get(s["id"], s["url"], intervallo=s.get("intervallo_s", 3), massimo=s.get("massimo", 5))
        if r.get("stato") != 200:
            continue
        try:
            voci = sentinella.leggi_kev(json.loads(r["testo"])) if s["tipo"] == "kev" else sentinella.leggi_rss(r["testo"])
        except Exception:
            continue
        for v in voci:
            if v.get("data") and v["data"] < limite:
                continue
            testo = f"{v['titolo']} {v.get('testo', '')}"
            out.append({"fonte": s["nome"], "id_fonte": s["id"], "titolo": v["titolo"], "link": v["link"],
                        "data": v.get("data", ""), "inventario": sentinella.nel_inventario(testo, inv),
                        "ransomware": "ransomware" in testo.lower()})
    out.sort(key=lambda v: v["data"], reverse=True)
    out.sort(key=lambda v: not v["inventario"])
    return out[:80]


def terre() -> dict:
    return json.loads((sentinella.DATI / "terre_110m.json").read_text(encoding="utf-8"))
