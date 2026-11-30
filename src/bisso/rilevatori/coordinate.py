"""Coordinate geografiche: punti anomali in un insieme, stesso punto con valori diversi tra documenti,
coordinate piane UTM che non corrispondono alle geografiche, superficie dichiarata vs calcolata.

Tutto si calcola in locale (nessuna fonte esterna): ellissoide WGS84, proiezione UTM con la serie di Krüger.
"""
from __future__ import annotations

import math
import re

from ..modello import Citazione, Rilievo
from ._testo import esatto, numero

_DMS = re.compile(r"(\d{1,3})\s*°\s*(\d{1,2})\s*['’′]\s*(\d{1,2}(?:[.,]\d+)?)\s*(?:''|’’|\"|″|”|')?\s*([NSEWO])?\b")
_ETICHETTA = re.compile(r"^\s*([A-Z]{1,2}\d{0,2}|P\d{1,2})\s+")
_UTM_NUM = re.compile(r"\b(\d{6}(?:[.,]\d+)?)\s+(\d{7}(?:[.,]\d+)?)\b")
_SUPERFICIE = re.compile(r"superficie[^.]{0,60}?(?:circa\s+)?(\d+(?:[.,]\d+)?)\s*(km\s*[²2]|m\s*[²2]|ha|ettari)", re.I)

A, F = 6378137.0, 1 / 298.257223563


def utm(lat: float, lon: float, zona: int | None = None) -> tuple[float, float, int]:
    """WGS84 -> UTM (serie di Krüger, precisione sub-millimetrica nella zona)."""
    zona = zona or int((lon + 180) // 6) + 1
    lon0 = math.radians(zona * 6 - 183)
    n = F / (2 - F)
    a_ = A / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64)
    al = [None, n / 2 - 2 * n ** 2 / 3 + 5 * n ** 3 / 16, 13 * n ** 2 / 48 - 3 * n ** 3 / 5, 61 * n ** 3 / 240]
    phi, lam = math.radians(lat), math.radians(lon) - lon0
    t = math.sinh(math.atanh(math.sin(phi)) - 2 * math.sqrt(n) / (1 + n) * math.atanh(2 * math.sqrt(n) / (1 + n) * math.sin(phi)))
    xi, eta = math.atan2(t, math.cos(lam)), math.atanh(math.sin(lam) / math.sqrt(1 + t * t))
    E = 500000 + 0.9996 * a_ * (eta + sum(al[j] * math.cos(2 * j * xi) * math.sinh(2 * j * eta) for j in (1, 2, 3)))
    N = 0.9996 * a_ * (xi + sum(al[j] * math.sin(2 * j * xi) * math.cosh(2 * j * eta) for j in (1, 2, 3)))
    return E, N if lat >= 0 else N + 10_000_000, zona


def _gradi(g, m, s) -> float:
    return int(g) + int(m) / 60 + numero(s) / 3600


def punti(docs) -> list[dict]:
    """Coppie lat/lon nella stessa riga, con etichetta (A, B, P1…) se la riga ne ha una."""
    out = []
    for k, d in docs.items():
        for ip, p in enumerate(d.pagine, 1):
            pos = 0
            for riga in p.split("\n"):
                ms = list(_DMS.finditer(riga))
                i = 0
                while i + 1 < len(ms):
                    a, b = ms[i], ms[i + 1]
                    if a.group(4) in ("E", "W", "O") or b.group(4) in ("N", "S"):
                        a, b = b, a
                    lat, lon = _gradi(*a.groups()[:3]), _gradi(*b.groups()[:3])
                    if 0 < lat < 90 and 0 <= lon < 180 and abs(lat - lon) > 1:
                        et = _ETICHETTA.match(riga)
                        utm_d = _UTM_NUM.search(riga[max(a.end(), b.end()):])
                        s0, e0 = min(a.start(), b.start()), max(a.end(), b.end())
                        out.append({"doc": k, "pagina": ip, "etichetta": et.group(1) if et else "", "lat": lat, "lon": lon,
                                    "testo": esatto(riga, s0, e0), "riga": riga.strip(), "off": pos,
                                    "utm": (numero(utm_d.group(1)), numero(utm_d.group(2))) if utm_d else None,
                                    "utm_testo": esatto(riga, max(a.end(), b.end()) + utm_d.start(),
                                                        max(a.end(), b.end()) + utm_d.end()) if utm_d else ""})
                    i += 2
                pos += len(riga) + 1
    return out


def _metri(p, q) -> float:
    dy = (p["lat"] - q["lat"]) * 111_132.0
    dx = (p["lon"] - q["lon"]) * 111_320.0 * math.cos(math.radians((p["lat"] + q["lat"]) / 2))
    return math.hypot(dx, dy)


def _gruppi(ps: list[dict]) -> list[list[dict]]:
    """Punti dello stesso documento e della stessa pagina, in righe vicine: un elenco o una tabella."""
    gr, cur = [], []
    for p in ps:
        if cur and (p["doc"] != cur[-1]["doc"] or p["pagina"] != cur[-1]["pagina"] or p["off"] - cur[-1]["off"] > 400):
            gr.append(cur)
            cur = []
        cur.append(p)
    if cur:
        gr.append(cur)
    return gr


def rileva(docs, caso=None, fonti=None) -> list[Rilievo]:
    ps = punti(docs)
    out: list[Rilievo] = []
    gruppi = _gruppi(ps)
    # 1. punto anomalo dentro un elenco (mediana delle distanze, robusta)
    for g in gruppi:
        if len(g) < 4:
            continue
        for p in g:
            altri = [q for q in g if q is not p]
            d_altri = sorted(_metri(p, q) for q in altri)
            tipico = sorted(_metri(a, b) for i, a in enumerate(altri) for b in altri[i + 1:])
            med = tipico[len(tipico) // 2]
            if d_altri[0] > max(1000, 8 * med):
                out.append(Rilievo(
                    id=f"GE{len(out) + 1}", tipo="numerica", gravita="alta",
                    titolo=f"{p['doc']}: il punto {p['etichetta'] or p['testo']} cade a {d_altri[0] / 1000:.1f} km dagli altri",
                    spiegazione=f"Negli altri punti dell'elenco la distanza tipica è {med:.0f} m; questo è a "
                                f"{d_altri[0]:.0f} m dal più vicino. Probabile errore di trascrizione di una cifra.",
                    citazioni=[Citazione(p["doc"], p["testo"])], origine="rilevatore:coordinate"))
    # 2. stesso punto etichettato in documenti diversi con coordinate diverse
    per_et: dict[str, list] = {}
    for g in gruppi:
        firma = tuple(sorted(p["etichetta"] for p in g if p["etichetta"]))
        for p in g:
            if p["etichetta"] and len(firma) >= 3:
                per_et.setdefault((firma, p["etichetta"]), []).append(p)
    for (firma, et), lst in per_et.items():
        docs_ = {}
        for p in lst:
            docs_.setdefault(p["doc"], p)
        lst = list(docs_.values())
        for i, a in enumerate(lst):
            for b in lst[i + 1:]:
                d_ = _metri(a, b)
                if d_ > 5:
                    out.append(Rilievo(
                        id=f"GE{len(out) + 1}", tipo="contraddizione", gravita="alta",
                        titolo=f"Punto {et}: {a['doc']} e {b['doc']} danno coordinate distanti {d_:,.0f} m",
                        spiegazione="Lo stesso vertice, nello stesso elenco di punti, ha coordinate diverse nei due documenti.",
                        citazioni=[Citazione(a["doc"], a["testo"]), Citazione(b["doc"], b["testo"])],
                        origine="rilevatore:coordinate"))
    # 3. coordinate piane dichiarate vs calcolate
    for p in ps:
        if not p["utm"]:
            continue
        E, N, z = utm(p["lat"], p["lon"])
        d_ = math.hypot(E - p["utm"][0], N - p["utm"][1])
        if fonti is not None:
            fonti.registra("calcolo", f"{p['doc']} {p['etichetta']} → UTM {z}N", f"scarto {d_:.2f} m",
                           "conforme" if d_ <= 2 else "difforme", p["doc"], dettaglio=f"calcolato E {E:.2f} N {N:.2f}")
        if d_ > 2:
            out.append(Rilievo(
                id=f"GE{len(out) + 1}", tipo="numerica", gravita="media",
                titolo=f"{p['doc']}: coordinate piane del punto {p['etichetta']} diverse dalle geografiche ({d_:.1f} m)",
                spiegazione=f"Dalle coordinate geografiche (WGS84) si ottiene UTM {z}N E {E:.2f}, N {N:.2f}.",
                citazioni=[Citazione(p["doc"], p["testo"]), Citazione(p["doc"], p["utm_testo"])],
                origine="rilevatore:coordinate"))
    # 4. superficie dichiarata vs poligono dei vertici A-B-C-D…
    for g in gruppi:
        vert = [p for p in g if re.fullmatch(r"[A-H]", p["etichetta"] or "")]
        if len(vert) < 3:
            continue
        lat0, lon0 = vert[0]["lat"], vert[0]["lon"]
        xy = [((p["lon"] - lon0) * 111_320 * math.cos(math.radians(lat0)), (p["lat"] - lat0) * 111_132) for p in vert]
        area = abs(sum(xy[i][0] * xy[i - 1][1] - xy[i - 1][0] * xy[i][1] for i in range(len(xy)))) / 2
        d = docs[g[0]["doc"]]
        visti_v = set()
        for ip, pg in enumerate(d.pagine, 1):
            for m in _SUPERFICIE.finditer(pg):
                v, u = numero(m.group(1)), m.group(2).lower().replace(" ", "")
                if (v, u) in visti_v:
                    continue
                visti_v.add((v, u))
                dich = v * (1e6 if u.startswith("km") else 1e4 if u in ("ha", "ettari") else 1)
                scarto = (dich - area) / area
                if fonti is not None:
                    fonti.registra("calcolo", f"{g[0]['doc']} superficie del poligono {'-'.join(p['etichetta'] for p in vert)}",
                                   f"calcolata {area:,.0f} m², dichiarata {dich:,.0f} m² ({scarto:+.1%})",
                                   "conforme" if abs(scarto) <= 0.05 else "difforme", g[0]["doc"])
                if abs(scarto) > 0.05:
                    out.append(Rilievo(
                        id=f"GE{len(out) + 1}", tipo="numerica", gravita="bassa", certezza="da verificare",
                        titolo=f"{g[0]['doc']}: superficie dichiarata {v} {m.group(2)} contro {area / 1e6:.4f} km² dai vertici",
                        spiegazione=f"Il poligono dei vertici {'-'.join(p['etichetta'] for p in vert)} misura {area:,.0f} m² "
                                    f"(scarto {scarto:+.1%}). Verificare se l'area è riferita allo stesso poligono.",
                        citazioni=[Citazione(g[0]["doc"], esatto(pg, m.start(), m.end()))] +
                                  [Citazione(p["doc"], p["testo"]) for p in vert[:1]],
                        origine="rilevatore:coordinate"))
    return out
