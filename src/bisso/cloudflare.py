"""Cloudflare Radar per l'osservatorio: traffico Internet dell'Italia e attacchi applicativi (layer 7) diretti
verso l'Italia, per paese di origine.

Serve un token API di Cloudflare con il permesso di lettura Radar. BISSO lo cerca nella variabile d'ambiente
CLOUDFLARE_API_TOKEN o nel file ~/.bisso/cloudflare_token (una riga, permessi 600). Il token non finisce mai nel
repository, nei report o nella pagina.

Le risposte restano in cache 15 minuti: Radar aggrega comunque a intervalli di 15 minuti o più.
Che cosa misurano, secondo la documentazione di Radar: il traffico è il volume di byte normalizzato che la rete
Cloudflare vede dall'Italia; gli attacchi layer 7 sono richieste HTTP mitigate, e il paese «bersaglio» è quello di
fatturazione della zona attaccata. Sono percentuali, non conteggi assoluti.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

API = "https://api.cloudflare.com/client/v4/radar"
VALIDITA_S = 15 * 60

# centroidi approssimati (lat, lon) dei paesi che compaiono più spesso come origine degli attacchi
CENTROIDI = {
    "US": (39.8, -98.6), "CN": (35.9, 104.2), "RU": (61.5, 105.3), "DE": (51.2, 10.4), "FR": (46.6, 2.2),
    "GB": (54.0, -2.0), "NL": (52.1, 5.3), "IT": (42.8, 12.6), "ES": (40.4, -3.7), "PT": (39.6, -8.0),
    "BR": (-14.2, -51.9), "IN": (21.0, 78.0), "JP": (36.2, 138.3), "KR": (36.5, 127.8), "SG": (1.35, 103.8),
    "HK": (22.3, 114.2), "TW": (23.7, 121.0), "VN": (14.1, 108.3), "ID": (-2.5, 118.0), "TH": (15.9, 100.9),
    "TR": (39.0, 35.2), "UA": (49.0, 31.4), "PL": (52.1, 19.4), "RO": (45.9, 25.0), "BG": (42.7, 25.5),
    "SE": (62.0, 15.0), "NO": (61.0, 9.0), "FI": (64.0, 26.0), "DK": (56.0, 10.0), "IE": (53.4, -8.2),
    "BE": (50.6, 4.6), "CH": (46.8, 8.2), "AT": (47.6, 14.1), "CZ": (49.8, 15.5), "HU": (47.2, 19.5),
    "GR": (39.1, 22.0), "IL": (31.0, 34.9), "IR": (32.4, 53.7), "AE": (23.4, 53.8), "SA": (23.9, 45.1),
    "EG": (26.8, 30.8), "ZA": (-30.6, 22.9), "NG": (9.1, 8.7), "KE": (0.0, 37.9), "MA": (31.8, -7.1),
    "CA": (56.1, -106.3), "MX": (23.6, -102.6), "AR": (-38.4, -63.6), "CL": (-35.7, -71.5), "CO": (4.6, -74.3),
    "AU": (-25.3, 133.8), "NZ": (-40.9, 174.9), "PK": (30.4, 69.3), "BD": (23.7, 90.4), "MY": (4.2, 102.0),
    "PH": (12.9, 121.8), "KZ": (48.0, 66.9), "BY": (53.7, 27.9), "LT": (55.2, 23.9), "LV": (56.9, 24.6),
    "EE": (58.6, 25.0), "SK": (48.7, 19.7), "SI": (46.2, 14.9), "HR": (45.1, 15.2), "RS": (44.0, 21.0),
    "MD": (47.4, 28.4), "LU": (49.8, 6.1), "SC": (-4.7, 55.5), "PA": (8.5, -80.8), "VG": (18.4, -64.6),
}


def token() -> str | None:
    t = os.environ.get("CLOUDFLARE_API_TOKEN", "").strip()
    if t:
        return t
    f = Path.home() / ".bisso" / "cloudflare_token"
    try:
        return f.read_text(encoding="utf-8").strip() or None
    except OSError:
        return None


def _chiama(percorso: str, params: dict, cache: Path, sessione=None) -> dict:
    cache.mkdir(parents=True, exist_ok=True)
    k = cache / ("cf-" + hashlib.sha256((percorso + json.dumps(params, sort_keys=True)).encode()).hexdigest()[:20] + ".json")
    if k.exists() and time.time() - k.stat().st_mtime < VALIDITA_S:
        return json.loads(k.read_text(encoding="utf-8"))
    t = token()
    if not t:
        return {"errore": "token"}
    if sessione is None:
        import requests
        sessione = requests
    r = sessione.get(f"{API}/{percorso}", params={**params, "format": "json"},
                     headers={"Authorization": f"Bearer {t}"}, timeout=20)
    if r.status_code != 200:
        if k.exists():                                   # dato vecchio, dichiarato, piuttosto che niente
            d = json.loads(k.read_text(encoding="utf-8"))
            d["vecchio"] = True
            return d
        return {"errore": f"HTTP {r.status_code}", "dettaglio": r.text[:200]}
    d = r.json()
    d["_letto"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    k.write_text(json.dumps(d), encoding="utf-8")
    return d


def radar(cache: Path, paese: str = "IT", sessione=None) -> dict:
    """{'traffico': {timestamps, values}, 'attacchi': [{da, nome, a, valore, lat, lon}], 'letto', 'errore'?}"""
    if not token():
        return {"errore": "token", "aiuto": "Crea un token API su dash.cloudflare.com con permesso di lettura "
                                            "Radar, poi salvalo in ~/.bisso/cloudflare_token (chmod 600) o in "
                                            "CLOUDFLARE_API_TOKEN, e riavvia BISSO."}
    out: dict = {"paese": paese}
    t = _chiama("netflows/timeseries", {"location": paese, "dateRange": "2d", "aggInterval": "15m"}, cache, sessione)
    if "errore" in t:
        out["errore"] = t["errore"]
    else:
        s = t.get("result", {}).get("serie_0", {})
        out["traffico"] = {"t": s.get("timestamps", []), "v": [float(x) for x in s.get("values", [])]}
        out["letto"] = t.get("_letto")
    a = _chiama("attacks/layer7/top/attacks", {"location": paese, "limitDirection": "TARGET", "limit": 20,
                                               "dateRange": "1d"}, cache, sessione)
    if "errore" in a:
        out.setdefault("errore", a["errore"])
    else:
        out["attacchi"] = []
        for x in a.get("result", {}).get("top_0", []):
            da = x.get("originCountryAlpha2", "")
            c = CENTROIDI.get(da)
            out["attacchi"].append({"da": da, "nome": x.get("originCountryName", da),
                                    "a": x.get("targetCountryAlpha2", paese), "valore": float(x.get("value", 0)),
                                    "lat": c[0] if c else None, "lon": c[1] if c else None})
    return out
