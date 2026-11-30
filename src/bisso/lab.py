"""Laboratorio: morfometria dello scheletro e filogenesi delle copie, con uscita dinamica e report statico.

`bisso lab` apre l'interfaccia (inserimento dei documenti e modalità di analisi); ogni passo del calcolo arriva
in diretta: scheletri estratti, iterazioni di Procrustes, griglia TPS, ricerca MP e ML, repliche del bootstrap
con i supporti che si aggiornano sui nodi. A fine corsa si scrive un report statico con l'albero in SVG, la
matrice in NEXUS e gli alberi in Newick, così che ogni numero si possa rifare con PAUP*, TNT o IQ-TREE.
`bisso lab --corpus CARTELLA` fa la stessa analisi senza interfaccia.
"""
from __future__ import annotations

import html
import json
import math
import os
import platform
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

import numpy as np

from . import __version__, caratteri, filogenesi as F, scheletro as S


# ---------------------------------------------------------------- albero → JSON per il disegno
def albero_json(t: F.Albero, taxa: list[str], esterno: int) -> dict:
    r = t.radicato_su(esterno)
    m = r.foglie_sotto()
    tutte = (1 << r.n) - 1

    def chiave(v):
        s = m[v]
        if s & 1:                           # chiave canonica: il lato senza la foglia 0 (come nel bootstrap)
            s = tutte ^ s
        return format(s, "x")

    def rec(v, prof):
        lun = float(r.bl[v]) if v != r.radice else 0.0
        nodo = {"id": int(v), "bl": round(lun, 6), "x": round(prof + lun, 6)}
        if v < r.n:
            nodo["nome"] = taxa[v]
        else:
            nodo["s"] = chiave(v)
            nodo["c"] = [rec(c, prof + lun) for c in r.figli[v]]
        return nodo
    return rec(r.radice, 0.0)


def _foglie(nodo):
    return [nodo["nome"]] if "nome" in nodo else [x for c in nodo["c"] for x in _foglie(c)]


def gruppi(radice: dict, supporti: dict[str, list[float]], esterni: set[str], soglia: float = 70.0, minimo: int = 3) -> list[dict]:
    """Cladi ben sostenuti (ML ≥ soglia), non annidati, con almeno `minimo` documenti e al più metà del gruppo interno:
    sono i «gruppi separati» del cladogramma."""
    cand = []
    tot = len([x for x in _foglie(radice) if x not in esterni])

    def visita(n):
        if "c" in n:
            f = [x for x in _foglie(n) if x not in esterni]
            sup = supporti.get(n["s"], [0, 0])
            if len(f) == len(_foglie(n)) and minimo <= len(f) <= max(minimo, tot // 2) and sup[1] >= soglia:
                cand.append((len(f), sup, n["s"], f))
            for c in n["c"]:
                visita(c)
    visita(radice)
    scelti, usati = [], set()
    for _, sup, s, f in sorted(cand, key=lambda x: (-x[0], -x[1][1])):
        if usati.isdisjoint(f):
            scelti.append({"s": s, "membri": f, "mp": sup[0], "ml": sup[1]})
            usati.update(f)
    for i, g in enumerate(scelti):
        g["nome"] = chr(ord("A") + i) if i < 26 else f"G{i + 1}"
    return scelti


# ---------------------------------------------------------------- esecuzione
class Lavoro:
    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.eventi: list[dict] = []
        self.cv = threading.Condition()
        self.fermato = False
        self.finito = False
        self.esito: dict | None = None
        self.testi: dict[str, str] = {}
        self.esame: str | None = None
        self.scheletri: dict = {}

    def emetti(self, tipo: str, **dati):
        with self.cv:
            self.eventi.append({"seq": len(self.eventi), "t": round(time.time(), 3), "tipo": tipo, **dati})
            self.cv.notify_all()

    def dopo(self, n: int, attesa: float = 15.0) -> list[dict]:
        with self.cv:
            if len(self.eventi) <= n and not self.finito:
                self.cv.wait(attesa)
            return self.eventi[n:]


_ALIAS = {"anac": "ANAC bando tipo", "anac2017": "anac-2017", "anac2021": "anac-2021", "piao": "piao-2022"}


def _modelli(nome: str) -> dict | None:
    """Il modello scelto: id della libreria («anac-2017»), famiglia («ANAC bando tipo») o «emerso» (dal corpus)."""
    from . import libreria
    if not nome or nome == "emerso":
        return None
    return libreria.gruppo(_ALIAS.get(nome, nome))


def _forma(modelli: dict | None) -> bool:
    return bool(modelli) and any(getattr(m, "estrazione", "") == "forma" for m in modelli.values())


def modello_emerso(testi: dict[str, str], minimo: float = 0.5) -> dict:
    """Un modello costruito dalle colonne conservate dell'allineamento multiplo dei titoli del corpus."""
    import re
    base = {k: S.estrai(k, t, {"vuoto": [("x", "x", r"(?!)")]}) for k, t in testi.items()}
    seq = {k: [x.titolo for x in s.sezioni] for k, s in base.items() if len(s.sezioni) >= 4}
    if len(seq) < 3:
        return {}
    ali = S.allineamento_titoli(seq, occupazione=minimo)
    righe = []
    for i, c in enumerate(c for c in ali["colonne"] if c["conservata"]):
        titoli = {S._norm(seq[k][j]) for k, j in c["membri"].items()}
        rx = "|".join(sorted({re.escape(t[:40]) for t in titoli}, key=len, reverse=True))
        righe.append((f"c{i + 1}", c["titolo"].capitalize(), rx))
    return {"Modello emerso": righe}


def _foglie(n):
    return [n["nome"]] if "nome" in n else [x for c in n["c"] for x in _foglie(c)]


def popolazione(esame: str, M, sks: dict, modelli: dict, ris: dict | None, rif: dict, supporti: dict,
                gr: list[dict], conf: dict | None, info: dict, testi: dict | None = None) -> dict:
    """Il documento in esame rispetto al corpus: forma, parenti nell'albero, testo in comune, sezioni."""
    from . import sintenia_testi as ST
    out = {"id": esame}
    sk = sks.get(esame)
    if esame not in M.taxa:
        out["incluso"] = False
        out["motivo"] = (f"il modello riconosce solo {len(sk.presenti) if sk else 0} sezioni del documento: troppo poche "
                         "per collocarlo; prova un altro modello o il modello emerso")
        return out
    out["incluso"] = True
    # forma: distanza di Procrustes dal consenso e posizione fra i documenti del corpus
    docs = (ris or {}).get("documenti", {})
    if esame in docs and docs[esame].get("distanza") is not None:
        dist = {k: d["distanza"] for k, d in docs.items() if d.get("distanza") is not None}
        v = dist[esame]
        out["forma"] = {"distanza": round(v, 4), "anomala": bool(docs[esame].get("anomala")),
                        "percentile": round(100 * sum(1 for x in dist.values() if x < v) / max(len(dist) - 1, 1), 1),
                        "mancanti": docs[esame].get("omesse") or docs[esame].get("mancanti") or []}
    elif ris is not None:
        out["forma"] = {"nota": "fuori dal morfospazio: troppo pochi punti omologhi riconosciuti per la sovrapposizione di Procrustes"}
    # sezioni del modello assegnato: presenti, mancanti, fuori ordine
    if sk:
        m = modelli.get(sk.modello) or next(iter(modelli.values()))
        attese = [k for k, _, _ in m]
        titoli = {k: t for k, t, _ in m}
        out["sezioni"] = {"modello": sk.modello, "presenti": [k for k in attese if k in sk.presenti],
                          "mancanti": [titoli[k] for k in attese if k not in sk.presenti],
                          "inversioni": sum(1 for a in sk.anomalie if a["tipo"] == "inversione d'ordine")}
    # parenti: il clade più piccolo che contiene il documento e almeno un altro documento, con il sostegno
    def cerca(n, cammino):
        if "nome" in n:
            return cammino + [n] if n["nome"] == esame else None
        for c in n["c"]:
            r = cerca(c, cammino + [n])
            if r:
                return r
        return None
    cammino = cerca(rif, []) or []
    parenti = []
    for nodo in reversed(cammino[:-1]):
        f = [x for x in _foglie(nodo) if x != esame and not x.startswith("[")]
        if f:
            parenti.append({"documenti": f, "supporto": supporti.get(nodo.get("s"), None)})
            if len(parenti) == 2:
                break
    out["parenti"] = parenti
    out["gruppo"] = next((g["nome"] for g in gr if esame in g["membri"]), None)
    # testo in comune con i documenti più vicini: confronto diretto, coppia per coppia
    out["vicini"] = []
    for k, sim in ST.vicini(M, esame, 5):
        r = {"id": k, "somiglianza": sim}
        if testi and k in testi:
            cp = ST.confronta({esame: testi[esame], k: testi[k]}, [esame, k], sks, max_estratti=2)["coppie"][0]
            r.update(quota_testo=cp["quota_da"], quota_altro=cp["quota_a"], stati=cp["stati"],
                     estratto=next((t.get("estratto") for t in sorted(cp["tratti"], key=lambda t: -t["parole"]) if t.get("estratto")), None))
        out["vicini"].append(r)
    return out


def esegui(lav: Lavoro, cartella_esiti: Path):
    c = lav.cfg
    e = lav.emetti
    t0 = time.time()
    try:
        cart = Path(c["cartella"]).expanduser()
        e("avvio", cartella=str(cart), cfg={k: v for k, v in c.items() if k != "cartella"},
          processi=c.get("processi") or os.cpu_count(), macchina=platform.machine())
        testi = S.carica_cartella(cart, c.get("filtro", ""))
        if len(testi) < 4:
            raise ValueError(f"servono almeno 4 documenti leggibili; trovati {len(testi)} in {cart}")
        # --- documento da collocare nella popolazione (il ponte dal fascicolo al corpus)
        esame = None
        if c.get("documento"):
            import re as _re
            pd = Path(c["documento"]).expanduser()
            td = S.carica_cartella(pd.parent, "^" + _re.escape(pd.stem) + "$") if pd.is_file() else {}
            if td:
                (k_doc, t_doc), = list(td.items())[:1]
                testi.pop(k_doc, None)               # già nel corpus: non lo si conta due volte
                esame = "ESAME_" + _re.sub(r"[^\w\-]+", "_", pd.stem)[:40]
                testi[esame] = t_doc
                e("esame", id=esame, nome=pd.name, percorso=str(pd.resolve()))
            else:
                e("fase", nome="documento in esame", testo=f"non leggibile, si prosegue senza: {pd}")
        lav.esame = esame
        e("documenti", n=len(testi), nomi=list(testi))
        modelli = _modelli(c.get("modello", "anac"))
        if modelli is None:
            e("fase", nome="modello emerso", testo="allineamento multiplo dei titoli del corpus")
            modelli = modello_emerso(testi)
            if not modelli:
                raise ValueError("troppo pochi titoli per costruire un modello dal corpus")
            e("modello", righe=[{"chiave": k, "titolo": t} for k, t, _ in modelli["Modello emerso"]])
        soglia_sez = c.get("min_sezioni") or (5 if _forma(modelli) else 6)
        sks = {}
        for k, t in testi.items():
            sk = S.estrai(k, t, modelli)
            sks[k] = sk
            n = max(sk.caratteri, 1)
            e("scheletro", id=k, modello=sk.modello, implicita=sk.implicita,
              sezioni=[{"num": x.numero, "titolo": x.titolo[:80], "omologo": x.omologo,
                        "a": round(x.inizio / n, 4), "b": round(x.fine / n, 4)} for x in sk.sezioni],
              anomalie=[a["tipo"] for a in sk.anomalie if a["tipo"] != "sezione senza omologo"])
            if lav.fermato:
                return
        chiavi = []
        for m in modelli.values():
            for k, _, _ in m:
                if k not in chiavi:
                    chiavi.append(k)
        e("chiavi", chiavi=chiavi, titoli={k: t for m in modelli.values() for k, t, _ in m})
        # --- morfometria
        if c.get("morfometria", True):
            e("fase", nome="Procrustes", testo="analisi di Procrustes generalizzata, senza rotazione")
            passo = {"n": 0}

            def gpa_evento(x):
                passo["n"] += 1
                e("gpa", giro=x["giro"], delta=x["delta"], allineate=x["allineate"], consenso=x["consenso"])
                time.sleep(0.25 if c.get("lento", True) else 0)

            ris = S.analizza(testi, modelli, ascolta_gpa=gpa_evento, min_presenti=soglia_sez)
            docs = {k: {kk: d.get(kk) for kk in ("punteggi", "distanza", "anomala", "configurazione", "mancanti",
                                                  "energia", "modello", "omologhi")}
                    for k, d in ris["documenti"].items() if d.get("configurazione")}
            e("morfospazio", usati=ris.get("usati", []), consenso=ris.get("consenso"), documenti=docs,
              pca=ris.get("pca"), allometria=ris.get("allometria"), soglia=ris.get("soglia_anomala"),
              emerso=(ris.get("modello_emerso") or {}).get("tutti", {}).get("righe"))
        else:
            ris = None
        if lav.fermato:
            return
        # --- matrice
        e("fase", nome="matrice", testo="blocchi copiati, sezioni, ordine, difetti")
        M, info = caratteri.matrice(testi, modelli, esterni=c.get("esterni", True), scheletri=sks,
                                     min_sezioni=soglia_sez)
        famiglie = set(c.get("famiglie") or ["blocco", "sezione", "ordine", "difetto"])
        tieni = np.array([t in famiglie for t in M.tipi])
        pos_tutte = M.posizioni
        M = F.Matrice(M.taxa, M.dati[:, tieni], [x for x, k in zip(M.nomi, tieni) if k],
                      [x for x, k in zip(M.tipi, tieni) if k], M.pesi[tieni])
        M.posizioni = [x for x, k in zip(pos_tutte, tieni) if k]
        # --- selezione sulle clausole: dN/dS sui siti che la famiglia tiene fermi
        sel_ris = None
        if c.get("selezione", True):
            from . import selezione as SE
            e("fase", nome="selezione", testo="dN/dS: obblighi e parole cambiati nei siti conservati della famiglia")
            try:
                sel_ris = SE.sintesi(SE.analizza({k: testi[k] for k in M.taxa if k in testi}, sks))
                e("selezione", **sel_ris)
            except Exception as x:
                e("fase", nome="selezione", testo=f"non disponibile: {x}")
        # --- codici uniformi delle foglie
        from . import otu
        etich = otu.etichette(M.taxa, otu.anni_da_cartella(cart))
        for k, sk in sks.items():
            if k in etich:
                etich[k]["modello"] = sk.modello
        e("otu", etichette=etich)
        # --- confronto fra testi: i documenti più legati, con i tratti in comune
        from . import sintenia_testi as ST
        lav.testi, lav.scheletri = testi, sks
        conf_ris = None
        try:
            scelti = ([esame] + [k for k, _ in ST.vicini(M, esame, 3)]) if esame in M.taxa else ST.scelta_iniziale(M)
            if len(scelti) >= 2:
                conf_ris = ST.confronta(testi, scelti, sks)
                e("confronto", **conf_ris)
        except Exception as x:          # il confronto è un pannello in più: non ferma l'analisi
            e("fase", nome="confronto", testo=f"confronto non disponibile: {x}")
        doc_idx = [i for i, t in enumerate(M.taxa) if not t.startswith("[")]
        # --- linkage disequilibrium fra i blocchi
        from . import rete as RT
        ld_ris = None
        if c.get("ld", True):
            jb = [j for j, t in enumerate(M.tipi) if t == "blocco"]
            if len(jb) >= 3:
                e("fase", nome="linkage disequilibrium", testo="r², D' e test dei quattro gameti fra i blocchi copiati")
                Xb = M.dati[np.ix_(doc_idx, jb)]
                ld_ris = RT.ld(Xb, [M.posizioni[j] for j in jb], massimo=int(c.get("ld_max", 200)))
                ld_ris["nomi"] = [M.nomi[jb[j]][8:60] for j in ld_ris["caratteri"]]
                e("ld", **ld_ris)
        # --- median-joining network
        rete_ris = None
        if c.get("rete", True):
            e("fase", nome="median-joining", testo=f"rete di minima estensione e vettori mediani (ε = {c.get('eps', 0)})")
            Xd = M.dati[doc_idx]
            ok = (Xd >= 0).all(0)
            rete_ris = RT.median_joining(Xd[:, ok], M.pesi[ok], eps=float(c.get("eps", 0)), max_mediani=int(c.get("max_mediani", 300)),
                                         ascolta=lambda x: e("rete_giro", **x))
            rete_ris["membri"] = [[M.taxa[doc_idx[i]] for i in g] for g in rete_ris["membri"]]
            e("rete", **rete_ris)
        pat, w = M.pattern()
        esterno = M.taxa.index(info["esterni"][0]) if info["esterni"] else 0
        e("matrice", taxa=len(M.taxa), colonne=int(M.dati.shape[1]), pattern=int(pat.shape[1]), caratteri=float(w.sum()),
          famiglie=info["caratteri"], esterno=M.taxa[esterno], esclusi=info["esclusi"])
        if pat.shape[1] == 0 or float(w.sum()) <= 0:
            raise ValueError("nessun carattere informativo: i documenti non condividono blocchi di testo che altri non hanno, "
                             "né differenze di struttura rispetto al modello; non c'è nulla su cui costruire un albero")
        rng = np.random.default_rng(int(c.get("seme", 1)))
        # --- MP
        alberi = {}
        if c.get("mp", True):
            e("fase", nome="massima parsimonia", testo="Fitch, partenze NJ e addizione casuale, scambi NNI")
            tmp, L = F.analisi_mp(pat, w, rng, partenze=int(c.get("partenze", 5)),
                                  ascolta=lambda x: e("mp_giro", **x))
            ci, ri = F.ci_ri(tmp, pat, w)
            alberi["mp"] = tmp
            e("albero", metodo="mp", lunghezza=L, ci=round(ci, 4), ri=round(ri, 4), albero=albero_json(tmp, M.taxa, esterno))
        if lav.fermato:
            return
        # --- ML
        if c.get("ml", True):
            e("fase", nome="massima verosimiglianza", testo="Mk a due stati con correzione Mkv, NNI e ottimizzazione dei rami")
            V = F.Verosimiglianza(pat, w)
            partenza = alberi.get("mp") or F.neighbor_joining(F.hamming(pat, w))
            tml, lnl = F.ricerca_ml(V, partenza, ascolta=lambda x: e("ml_giro", **x))
            alberi["ml"] = tml
            e("albero", metodo="ml", lnL=round(lnl, 3), albero=albero_json(tml, M.taxa, esterno))
        if lav.fermato:
            return
        # --- bootstrap
        rep = int(c.get("bootstrap", 200))
        riferimento = alberi.get("ml") or alberi.get("mp")
        chiavi_rif = {format(s, "x") for s in riferimento.bipartizioni()}
        supporti: dict[str, list[float]] = {}
        conte = {"mp": {}, "ml": {}, "n": 0}
        if rep > 0:
            e("fase", nome="bootstrap", testo=f"{rep} repliche, ricerca MP{' e ML' if c.get('ml', True) else ''} per ognuna")
            ultimo = {"t": 0.0}

            def boot(x):
                conte.update({"mp": x["mp"], "ml": x["ml"], "n": x["fatte"]})
                if time.time() - ultimo["t"] > 0.4 or x["fatte"] == x["totale"]:
                    ultimo["t"] = time.time()
                    sup = {}
                    for s in chiavi_rif:
                        k = int(s, 16)
                        sup[s] = [round(100 * x["mp"].get(k, 0) / x["fatte"], 1), round(100 * x["ml"].get(k, 0) / x["fatte"], 1)]
                    e("bootstrap", fatte=x["fatte"], totale=x["totale"], supporti=sup)
                if lav.fermato:
                    raise KeyboardInterrupt
            try:
                F.bootstrap(pat, w, repliche=rep, seme=int(c.get("seme", 1)), ml=c.get("ml", True),
                            processi=c.get("processi"), ascolta=boot)
            except KeyboardInterrupt:
                return
            for s in chiavi_rif:
                k = int(s, 16)
                supporti[s] = [round(100 * conte["mp"].get(k, 0) / max(conte["n"], 1), 1),
                               round(100 * conte["ml"].get(k, 0) / max(conte["n"], 1), 1)]
        rif_json = albero_json(riferimento, M.taxa, esterno)
        gr = gruppi(rif_json, supporti, set(info["esterni"][:1]))
        e("gruppi", gruppi=gr)
        pop = None
        if esame:
            pop = popolazione(esame, M, sks, modelli, ris, rif_json, supporti, gr, conf_ris, info, testi)
            e("popolazione", **pop)
        # --- report
        out = cartella_esiti
        out.mkdir(parents=True, exist_ok=True)
        (out / "matrice.nex").write_text(M.nexus(), encoding="utf-8")
        et = {int(s, 16): f"{v[0]:.0f}/{v[1]:.0f}" for s, v in supporti.items()} if supporti else None
        if "ml" in alberi:
            (out / "albero_ml.nwk").write_text(alberi["ml"].newick(M.taxa, esterno, et) + "\n", encoding="utf-8")
        if "mp" in alberi:
            (out / "albero_mp.nwk").write_text(alberi["mp"].newick(M.taxa, esterno, et) + "\n", encoding="utf-8")
        esito = {"versione": __version__, "data": datetime.now().isoformat(timespec="seconds"), "cfg": {k: v for k, v in c.items()},
                 "matrice": {"taxa": M.taxa, "esterno": M.taxa[esterno], "colonne": int(M.dati.shape[1]), "pattern": int(pat.shape[1]),
                             "caratteri": float(w.sum()), "famiglie": info["caratteri"], "esclusi": info["esclusi"]},
                 "mp": next((x for x in reversed(lav.eventi) if x["tipo"] == "albero" and x["metodo"] == "mp"), None),
                 "ml": next((x for x in reversed(lav.eventi) if x["tipo"] == "albero" and x["metodo"] == "ml"), None),
                 "riferimento": rif_json, "supporti": supporti, "repliche": conte["n"], "gruppi": gr,
                 "otu": etich, "ld": ld_ris, "rete": rete_ris, "confronto": conf_ris, "chiavi": chiavi, "popolazione": pop, "selezione": sel_ris,
                 "morfometria": {k: v for k, v in (ris or {}).items() if k in ("usati", "consenso", "pca", "allometria", "soglia_anomala", "modelli")}
                 | {"documenti": {k: {kk: d.get(kk) for kk in ("punteggi", "distanza", "anomala", "configurazione", "mancanti", "energia", "modello")}
                                  for k, d in (ris or {}).get("documenti", {}).items() if d.get("configurazione")}} if ris else None,
                 "scheletri": {k: {"modello": s.modello, "sezioni": [[x.numero, x.titolo, x.omologo, round(x.inizio / max(s.caratteri, 1), 4), round(x.fine / max(s.caratteri, 1), 4)] for x in s.sezioni],
                                   "anomalie": [a for a in s.anomalie if a["tipo"] != "sezione senza omologo"]} for k, s in sks.items()},
                 "titoli_modello": {k: t for m in modelli.values() for k, t, _ in m},
                 "durata_s": round(time.time() - t0, 1)}
        (out / "risultati.json").write_text(json.dumps(esito, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
        from .lab_report import report
        (out / "report.html").write_text(report(esito), encoding="utf-8")
        lav.esito = esito
        e("fine", cartella=str(out), durata=esito["durata_s"], file=["report.html", "matrice.nex", "albero_ml.nwk", "albero_mp.nwk", "risultati.json"])
    except Exception as x:
        e("errore", messaggio=f"{type(x).__name__}: {x}", traccia=traceback.format_exc()[-1500:])
    finally:
        with lav.cv:
            lav.finito = True
            lav.cv.notify_all()


# ---------------------------------------------------------------- server
def avvia(porta: int = 8765, apri: bool = True, esiti: Path | None = None):
    """Il laboratorio dentro l'applicazione unica, aperto sulla vista dei corpus."""
    from .app import avvia as avvia_app
    avvia_app(porta=porta, apri=apri, esiti_lab=esiti, inizio="/corpus")


def gestore(esiti: Path | None = None):
    """La classe che risponde alle richieste del laboratorio (pagina, flusso, esiti, modelli, confronto)."""
    from http.server import BaseHTTPRequestHandler
    from urllib.parse import parse_qs, urlparse

    from .lab_pagina import PAGINA

    base = Path(esiti or Path.cwd() / "lab_esiti")
    lavori: dict[str, Lavoro] = {}

    class G(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, code, obj):
            b = json.dumps(obj, ensure_ascii=False, default=float).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if u.path == "/":
                b = PAGINA.replace("__VER__", __version__).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
            if u.path == "/flusso":
                lav = lavori.get(q.get("id", [""])[0])
                if not lav:
                    return self.send_error(404)
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                n = int(q.get("da", ["0"])[0])
                try:
                    while True:
                        nuovi = lav.dopo(n)
                        for ev in nuovi:
                            self.wfile.write(f"data: {json.dumps(ev, ensure_ascii=False, default=float)}\n\n".encode())
                            n = ev["seq"] + 1
                        if not nuovi:
                            self.wfile.write(b": battito\n\n")
                        self.wfile.flush()
                        if lav.finito and n >= len(lav.eventi):
                            break
                except (BrokenPipeError, ConnectionResetError):
                    pass
                return
            if u.path.startswith("/esiti/"):
                f = (base / u.path[len("/esiti/"):]).resolve()
                if base.resolve() in f.parents and f.is_file():
                    b = f.read_bytes()
                    tipo = {".html": "text/html; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml"}.get(f.suffix, "text/plain; charset=utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", tipo)
                    if f.suffix in (".nex", ".nwk"):
                        self.send_header("Content-Disposition", f'attachment; filename="{f.name}"')
                    self.send_header("Content-Length", str(len(b)))
                    self.end_headers()
                    self.wfile.write(b)
                    return
                return self.send_error(404)
            if u.path == "/cartelle":
                p = Path(q.get("p", ["~"])[0]).expanduser()
                try:
                    voci = sorted([x.name for x in p.iterdir() if x.is_dir() and not x.name.startswith(".")])[:300]
                    docs = sorted(x.name for x in p.iterdir() if x.suffix.lower() in (".pdf", ".txt", ".docx", ".md"))
                    schemi = sorted(x.name for x in p.iterdir() if x.suffix.lower() == ".json")
                    return self._json(200, {"p": str(p), "su": str(p.parent), "cartelle": voci, "documenti": len(docs),
                                            "file": (docs + schemi)[:500]})
                except Exception as x:
                    return self._json(400, {"errore": str(x)})
            if u.path in ("/guida", "/guida.md"):
                from .guida import html_guida
                b = html_guida().encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
            if u.path.startswith("/guida/img/"):
                f = (Path(__file__).parent / "guida_img" / Path(u.path).name)
                if f.is_file():
                    b = f.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/png")
                    self.send_header("Content-Length", str(len(b)))
                    self.end_headers()
                    self.wfile.write(b)
                    return
                return self.send_error(404)
            if u.path == "/modelli":
                from . import libreria
                el = libreria.elenco()
                return self._json(200, {"modelli": [{k: m.get(k) for k in ("id", "nome", "descrizione", "dominio", "categoria", "famiglia",
                                                                          "estrazione", "fonte", "versione", "origine")} | {"sezioni": len(m["sezioni"])}
                                                    for m in el.values()],
                                        "famiglie": libreria.famiglie(), "categorie": libreria.CATEGORIE, "domini": libreria.DOMINI,
                                        "cartella_utente": str(libreria.cartella_utente())})
            if u.path == "/modello":
                from . import libreria
                m = libreria.elenco().get(q.get("id", [""])[0])
                return self._json(200 if m else 404, m or {"errore": "modello non trovato"})
            self.send_error(404)

        def do_POST(self):
            u = urlparse(self.path)
            n = int(self.headers.get("Content-Length", 0))
            cfg = json.loads(self.rfile.read(n) or b"{}")
            if u.path == "/avvia":
                ident = datetime.now().strftime("%Y%m%d-%H%M%S")
                lav = Lavoro(cfg)
                lavori[ident] = lav
                threading.Thread(target=esegui, args=(lav, base / ident), daemon=True).start()
                return self._json(200, {"id": ident})
            if u.path.startswith("/modelli/"):
                from . import editor_modelli as E
                from . import libreria
                try:
                    if u.path == "/modelli/salva":
                        p = libreria.salva(cfg["modello"])
                        return self._json(200, {"ok": True, "percorso": str(p), "id": p.stem})
                    if u.path == "/modelli/prova":
                        testi = E.testi_da(cfg["cartella"], cfg.get("filtro", ""))
                        if not testi:
                            return self._json(400, {"errore": "nessun documento leggibile nella cartella"})
                        return self._json(200, E.prova(cfg["modello"], testi))
                    if u.path == "/modelli/proponi":
                        if cfg.get("da") == "corpus":
                            testi = E.testi_da(cfg["cartella"], cfg.get("filtro", ""))
                            return self._json(200, {"sezioni": E.da_corpus(testi, float(cfg.get("minimo", 0.5)))})
                        if str(cfg.get("percorso", "")).lower().endswith(".json"):
                            # uno schema di fascicolo o il modello di un collega: si apre per intero nell'editor
                            d = json.loads(Path(cfg["percorso"]).expanduser().read_text(encoding="utf-8"))
                            for k in ("documento", "precedente", "fonti_file"):
                                d.pop(k, None)
                            m = libreria.normalizza(d)
                            m.pop("sezioni_ricavate", None)
                            return self._json(200, {"modello": m, "sezioni": m["sezioni"]})
                        testi = E.testi_da(cfg["percorso"])
                        if not testi:
                            return self._json(400, {"errore": "documento non leggibile (PDF senza testo? serve pdftotext)"})
                        return self._json(200, {"sezioni": E.da_testo(next(iter(testi.values())), cfg.get("estrazione", "numerata"))})
                except (KeyError, ValueError, OSError) as x:
                    return self._json(400, {"errore": str(x)})
                return self.send_error(404)
            if u.path == "/confronto":
                from . import sintenia_testi as ST
                lav = lavori.get(cfg.get("id"))
                docs = [d for d in cfg.get("documenti", []) if lav and d in lav.testi][:6]
                if not lav or len(docs) < 2:
                    return self._json(400, {"errore": "servono almeno due documenti di un'analisi in corso o finita"})
                return self._json(200, ST.confronta(lav.testi, docs, lav.scheletri, n=int(cfg.get("n", 8))))
            if u.path == "/ferma":
                lav = lavori.get(cfg.get("id"))
                if lav:
                    lav.fermato = True
                return self._json(200, {"ok": True})
            self.send_error(404)

    G.base_lab = base
    G.lavori = lavori
    return G


def senza_interfaccia(cfg: dict, out: Path) -> dict:
    lav = Lavoro(cfg)
    th = threading.Thread(target=esegui, args=(lav, out), daemon=True)
    th.start()
    n = 0
    while True:
        for ev in lav.dopo(n, 1.0):
            n = ev["seq"] + 1
            t = ev["tipo"]
            if t == "fase":
                print(f"· {ev['nome']}: {ev['testo']}")
            elif t == "albero":
                print(f"  albero {ev['metodo'].upper()}: " + (f"lunghezza {ev['lunghezza']:.0f}, CI {ev['ci']}, RI {ev['ri']}" if ev["metodo"] == "mp" else f"lnL {ev['lnL']}"))
            elif t == "bootstrap" and (ev["fatte"] % 25 == 0 or ev["fatte"] == ev["totale"]):
                print(f"  bootstrap {ev['fatte']}/{ev['totale']}")
            elif t == "matrice":
                print(f"  matrice: {ev['taxa']} taxa, {ev['caratteri']:.0f} caratteri, {ev['pattern']} pattern, esterno {ev['esterno']}")
            elif t == "errore":
                print("ERRORE", ev["messaggio"])
            elif t == "fine":
                print(f"→ {Path(ev['cartella']) / 'report.html'}  ({ev['durata']} s)")
        if lav.finito and n >= len(lav.eventi):
            break
    return lav.esito or {}
