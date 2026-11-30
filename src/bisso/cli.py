"""Riga di comando: bisso analizza | gui | banco | regia | doi"""
from __future__ import annotations

import argparse
import json
from collections import Counter
import sys
from pathlib import Path

from . import __version__


def _analizza(a):
    from .analisi import analizza
    from .modello import Caso
    from .verifica import Impostazioni
    from pathlib import Path
    percorso = Path(a.caso).expanduser()
    if percorso.is_file() and percorso.suffix.lower() != ".json" or percorso.is_dir() and not (percorso / "caso.json").exists():
        from .gui import caso_da_percorso        # un documento o una cartella di documenti: fascicolo al volo
        cart = caso_da_percorso(Path(a.out or ".").expanduser() / "fascicoli", percorso)
        print(f"fascicolo creato in {cart}")
        percorso = cart
        if a.out is None:
            a.out = str(cart / "esiti")
    caso = Caso.carica(str(percorso))
    imp = Impostazioni(a.livello, a.soglia, not a.senza_ancore)
    ris = analizza(caso, imp, rilevatori=a.rilevatori.split(",") if a.rilevatori is not None else None,
                   proposte=a.proposte, proponi=a.proponi, consenti_invio=a.consenti_invio, modello=a.modello,
                   offline=a.offline, email=a.email)
    out = ris.salva(a.out)
    rie = ris.riepilogo()
    print(f"{rie['verificati']}/{rie['rilievi']} rilievi verificati · vincoli critici: {rie['critici']} nel principale, "
          f"{rie['critici_altri_documenti']} negli altri documenti"
          f" · respinti: {', '.join(rie['respinti']) or 'nessuno'}")
    for k, p in out.items():
        print(f"  {k:10s} {p}")


def _banco_confronti(a):
    from .ingest import carica
    from .modello import Caso
    from .mutazioni import esegui
    caso = Caso.carica(a.caso)
    docs = {k: carica(k, v.get("titolo", k), caso.percorso_doc(k)) for k, v in caso.documenti.items()}
    r = esegui(docs, caso, n=a.n, seme=a.seme)
    rip = r.riepilogo()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "banco_confronti.json").write_text(json.dumps({"riepilogo": rip, "mutazioni": [m.__dict__ for m in r.mutazioni],
                                                          "rilievi_originale": [x.titolo for x in r.falsi_allarmi]},
                                                         ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Rilievi sul fascicolo originale: {rip['rilievi_sul_originale']} (da leggere: veri problemi o rumore)")
    print(f"Mutazioni trovate: {rip['trovate']}/{rip['mutazioni']} su valori scelti a caso nel principale")
    print(f"  di cui con riscontro in altri documenti: {rip['trovate_con_riscontro']}/{rip['mutazioni_con_riscontro']}")
    print(f"Verificabilità per confronto: {rip['con_riscontro']}/{rip['valori_principale']} valori del principale")
    print(out / "banco_confronti.json")


def _banco(a):
    if a.confronti:
        return _banco_confronti(a)
    from .analisi import analizza
    from .banco import banco_rilevatori, banco_verificatore, salva, tabella
    from .modello import Caso
    caso = Caso.carica(a.caso)
    ris = analizza(caso, offline=True)
    cit = [c for r in ris.rilievi for c in r.citazioni if c.trovata]
    prove = banco_verificatore(ris.docs, cit, a.n, a.seme)
    ril = banco_rilevatori(ris.docs, a.seme)
    out = salva(prove, ril, Path(a.out))
    for r in tabella(prove):
        print("  ".join(f"{v:>22s}" if i else f"{v:14s}" for i, v in enumerate(r.values())))
    print(out["sintesi"])


def _vetrina(a):
    from .vetrina import costruisci
    cartelle = []
    for c in a.cartelle:
        for caso in sorted(Path(c).rglob("caso.json")):
            if (caso.parent / "esiti" / "risultati.json").exists():
                cartelle.append(caso.parent)
    sk = sorted({j for c in a.cartelle for j in Path(c).rglob("scheletro.json")})
    sc = sorted({j for c in a.cartelle for j in Path(c).rglob("schema.json") if (j.parent / "schema.html").exists()})
    print(costruisci(cartelle, Path(a.out), a.titolo, sk, sc), f"({len(cartelle)} casi, {len(sk)} morfospazi, {len(sc)} confronti con lo schema)")


def _regia(a):
    from .regia import genera
    ev = [json.loads(l) for l in Path(a.traccia).read_text(encoding="utf-8").splitlines() if l.strip()]
    print(genera(ev, Path(a.out), a.titolo))


def _doi(a):
    from .fonti import Fonti
    print(json.dumps(Fonti(cache=a.cache, email=a.email).doi(a.doi), ensure_ascii=False, indent=1))


def _scheletro(a):
    from pathlib import Path
    from . import scheletro
    from .morfospazio import pagina
    testi = scheletro.carica_cartella(Path(a.cartella), a.filtro)
    if not testi:
        sys.exit(f"nessun documento in {a.cartella} (filtro: {a.filtro})")
    ris = scheletro.analizza(testi, rotazione=a.rotazione)
    if a.banco:
        ris["banco"] = scheletro.banco(testi, a.banco, a.seme)
        for k, v in ris["banco"]["ricordo"].items():
            print(f"  ricordo {k:11s} {v['rilevati']:4d}/{v['iniettati']:<4d} {v['quota']}")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "scheletro.json").write_text(json.dumps(ris, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    (out / "morfospazio.html").write_text(pagina(ris, a.titolo), encoding="utf-8")
    n_an = sum(1 for d in ris["documenti"].values() for x in d.get("anomalie", []) if x["tipo"] != "sezione senza omologo")
    print(f"{len(testi)} documenti · {len(ris.get('usati', []))} punti omologhi · {n_an} anomalie di struttura")
    if ris.get("pca"):
        v = ris["pca"]["varianza"]
        print(f"PC1 {v[0]:.1%} · PC2 {v[1]:.1%} · allometria R² {ris['allometria']['r2_pc1']:.2f}")
    print(f"→ {out / 'morfospazio.html'}")


def _schema(a):
    from pathlib import Path
    from . import schema
    sp = Path(a.schema).expanduser()
    sc = schema.carica_schema(a.schema)
    base = sp.parent if sp.is_file() else Path.cwd()
    if not a.documento and not sc.get("documento"):
        raise SystemExit("indica il documento: bisso schema MODELLO --documento file.pdf")
    rel = lambda x: Path(x) if Path(x).is_absolute() else base / x
    doc = Path(a.documento) if a.documento else rel(sc["documento"])
    fonti = {k: rel(v) for k, v in sc.get("fonti_file", {}).items()}
    for f in a.fonte or []:
        k, v = f.split("=", 1)
        fonti[k] = Path(v)
    prec = Path(a.precedente) if a.precedente else (rel(sc["precedente"]) if sc.get("precedente") else None)
    out = Path(a.out) if a.out else base / "schema"
    r = schema.esegui(sc, doc, fonti, prec, out)
    c = r["confronto"]
    n = Counter(x["esito"] for x in c["righe"])
    print(f"{doc.name}: {len(c['righe'])} elementi · {n['titolo']} in un titolo · {n['solo nel testo']} solo nel testo · "
          f"{n['assente'] + n['parte assente']} assenti · {len(c['anomalie'])} anomalie di numerazione")
    for x in c["righe"]:
        if x["esito"] != "titolo":
            print(f"  {x['esito']:15s} {x['titolo']}")
    print(f"→ {out / 'schema.html'}")


def _lab(a):
    from pathlib import Path
    from . import lab
    if a.corpus:
        cfg = {"cartella": a.corpus, "filtro": a.filtro, "modello": a.modello, "bootstrap": a.bootstrap, "seme": a.seme,
               "partenze": a.partenze, "processi": a.processi, "mp": not a.senza_mp, "ml": not a.senza_ml,
               "morfometria": not a.senza_morfometria, "lento": False, "esterni": not a.senza_esterni, "min_sezioni": a.min_sezioni}
        lab.senza_interfaccia(cfg, Path(a.out or "lab_esiti/corsa"))
    else:
        lab.avvia(a.porta, not a.non_aprire, Path(a.out) if a.out else None)


def _sentinella(a):
    from pathlib import Path
    from .app import avvia, esegui_sentinella
    if a.testi:
        import shutil
        mio = Path.home() / ".bisso" / "sentinella_testi.json"
        if not mio.exists():
            mio.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(Path(__file__).parent / "dati" / "sentinella_testi.json", mio)
            print(f"creato {mio}")
        print(f"modifica i valori in {mio} e ricarica la pagina della sentinella (non serve riavviare BISSO)")
        return
    if not a.scansiona:
        return avvia(porta=a.porta, apri=not a.non_aprire, inizio="/sentinella")
    cfg = {"giorni": a.giorni, "parole": a.parole, "max_disciplinari": a.max_disciplinari, "inventario": a.inventario,
           "offline": a.offline, "sorgenti": a.sorgenti, "contatto": a.contatto}
    out = esegui_sentinella(cfg, Path(a.out) if a.out else None)
    import json
    es = json.loads((out / "esito.json").read_text(encoding="utf-8"))
    for k, s in es["sorgenti"].items():
        print(f"{s['nome']:<42} {s['stato']:<28} voci {s['voci']:>4} · nuove {s['nuove']:>4} · pertinenti {s['pertinenti']:>4}")
    for h, x in es["host"].items():
        print(f"  {h:<40} richieste {x['richieste']}/{x['massimo']} · cache {x['cache']}" + (f" · FERMO: {x['fermo']}" if x["fermo"] else ""))
    rig = [v for v in es["voci"] if v["inventario"]]
    cat = [v for v in es["voci"] if v["catalogo"]]
    print(f"ti riguardano {len(rig)} · citano il catalogo {len(cat)} · clausole R1–R6 {len(es['clausole'])}")
    for v in rig + cat:
        print(f"  - {v['data']} {v['titolo'][:110]}  [{', '.join(v['inventario'] or [c['chiave'] for c in v['catalogo']])}]")
    print(f"report: {out / 'report.html'}")


def _gui(a):
    from .gui import avvia
    avvia(a.cartella, a.porta, not a.non_aprire, a.caso)


def _app(a):
    from pathlib import Path
    from .app import avvia
    avvia(porta=a.porta, apri=not a.non_aprire, cartella=a.cartella, esiti_lab=Path(a.out) if a.out else None)


def _selezione(a):
    from pathlib import Path
    from . import lab, selezione
    from . import scheletro as S
    testi = S.carica_cartella(Path(a.corpus).expanduser(), a.filtro)
    modelli = lab._modelli(a.modello) or lab.modello_emerso(testi)
    sks = {k: S.estrai(k, t, modelli) for k, t in testi.items()}
    r = selezione.analizza(testi, sks)
    print(f"{len(testi)} documenti · {r['siti_conservati']} siti conservati · {len(r['segnalate'])} sezioni segnalate su {len(r['righe'])}")
    print("\nsezione                  ω      dN        dS       siti N  siti S")
    for p in r["profilo"]:
        if p["siti_N"]:
            print(f"  {p['sezione']:<20} {p['omega']:6.2f}  {p['dN']:.4f}   {p['dS']:.4f}   {p['siti_N']:6d}  {p['siti_S']:6d}")
    print("\nda leggere (più obblighi cambiati rispetto all'atteso):")
    for x in selezione.sintesi(r, 10)["classifica"]:
        print(f"  {x['documento'][:34]:<34} {x['sezione']:<16} {x['N']}/{x['siti_N']} attesi {x['atteso_N']:.2f} p {x['p']:.1e} q {x['q']:.2f}")
        for e in x["esempi"][:2]:
            print(f"      …{e['contesto']} {e['famiglia']} → {e['documento']}")
    out = {"sintesi": selezione.sintesi(r, 50)}
    if a.banco:
        b = selezione.banco(testi, sks, prove=a.banco, quante=(1, 2, 3, 5))
        out["banco"] = b["riassunto"]
        print("\nbanco di mutazioni (N = obblighi cambiati, S = parole cambiate):")
        for k, v in b["riassunto"].items():
            print(f"  {k}: {v['prove']} prove · segnalata {v['segnalata']:.0%} · prima nel documento {v['prima_nel_documento']:.0%} · nel primo 1% {v['nel_primo_1%']:.0%}")
    if a.out:
        Path(a.out).mkdir(parents=True, exist_ok=True)
        (Path(a.out) / "selezione.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def _modelli_cli(a):
    from . import libreria
    if a.importa:
        p = libreria.importa(a.importa, a.id, a.categoria)
        print(f"importato: {p}")
        return 0
    el = libreria.elenco()
    if a.id:
        m = el.get(a.id)
        if not m:
            print(f"modello «{a.id}» non trovato", file=sys.stderr)
            return 1
        print(json.dumps({k: v for k, v in m.items() if k not in ("origine", "percorso")}, ensure_ascii=False, indent=1))
        return 0
    print(f"cartella dei tuoi modelli: {libreria.cartella_utente()}\n")
    for cat, nome in libreria.CATEGORIE.items():
        g = [m for m in el.values() if m.get("categoria", "altro") == cat]
        if g:
            print(nome)
            for m in g:
                print(f"  {m['id']:<18} {m.get('nome', ''):<26} {len(m['sezioni']):>3} sezioni  {m.get('estrazione', 'numerata'):<9} "
                      f"{'(tuo)' if m['origine'] == 'utente' else ''}{'  famiglia: ' + m['famiglia'] if m.get('famiglia') else ''}")
    return 0



def _ruoli(a):
    from . import libreria
    from .rilevatori.digitale import RUOLI, _KB as ATTI
    from .rilevatori.norme import _KB as NORME
    for r, nome in RUOLI.items():
        if a.ruolo and r != a.ruolo:
            continue
        print(f"\n== {nome} ==")
        print("Norme (rilevatore «norme»):")
        for k, v in NORME.items():
            if isinstance(v, dict) and r in v.get("ruoli", []):
                stato = f"abrogato dal {v['abrogato_dal']}" if v.get("abrogato_dal") else "vigente"
                print(f"  {k:16} {v['titolo'][:70]}  [{stato}{'' if v.get('verificato_online') else '; da riscontrare'}]")
        print("Determinazioni e atti (rilevatore «digitale»):")
        for k, v in ATTI["determinazioni"].items():
            if r in v.get("ruoli", []):
                extra = f" → {v['sostituita_da']} dal {v.get('dal') or 'data non riscontrata'}" if v.get("sostituita_da") else (" (bozza)" if v.get("bozza") else "")
                print(f"  {k:16} {v['oggetto'][:70]}{extra}")
        for c, v in ATTI["ue"].items():
            if isinstance(v, dict) and r in v.get("ruoli", []):
                print(f"  UE {c:12} {v['titolo'][:80]}")
        for g in ATTI["programmi"]:
            if r in g["ruoli"]:
                print(f"  programma       {g['nome']} ({g['autorita']})")
        for t in ATTI["scadenze"] + ATTI["termini_orari"] + ATTI["termini_giorni"]:
            if r in t.get("ruoli", []):
                print(f"  termine         {t['descrizione'][:100]}")
        mods = [f"{m['id']} ({m['nome']})" for m in libreria.elenco().values() if r in m.get("ruoli", [])]
        if mods:
            print("Modelli:", "; ".join(mods))
    print(f"\nCatalogo aggiornato al {ATTI['aggiornato_al']}.")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="bisso", description="Verifica visiva e verificabile della coerenza documentale")
    ap.add_argument("--version", action="version", version=f"bisso {__version__}")
    sub = ap.add_subparsers(required=True)

    p = sub.add_parser("analizza", help="analizza un caso (cartella con caso.json)")
    p.add_argument("caso")
    p.add_argument("--out", default="risultati")
    p.add_argument("--livello", default="normalizzato", choices=["identico", "normalizzato", "tollerante", "parafrasi"])
    p.add_argument("--soglia", type=float, default=None)
    p.add_argument("--senza-ancore", action="store_true", help="disattiva le ancore (numeri e negazioni devono coincidere)")
    p.add_argument("--rilevatori", default=None, help="elenco separato da virgole; vuoto = nessuno; assente = quelli del caso")
    p.add_argument("--proposte", default=None, help="file JSON di rilievi proposti (es. salvati da un modello)")
    p.add_argument("--proponi", action="store_true", help="fa proporre rilievi al modello (richiede --consenti-invio)")
    p.add_argument("--consenti-invio", action="store_true", help="consente l'invio del testo all'API del modello")
    p.add_argument("--modello", default="claude-sonnet-5-5")
    p.add_argument("--offline", action="store_true", help="fonti esterne solo dalla cache")
    p.add_argument("--email", default="", help="email per le API aperte (polite pool)")
    p.set_defaults(f=_analizza)

    p = sub.add_parser("banco", help="banco di prova a mutazioni su un caso")
    p.add_argument("caso")
    p.add_argument("--n", type=int, default=40, help="citazioni campionate")
    p.add_argument("--seme", type=int, default=1)
    p.add_argument("--out", default="banco")
    p.add_argument("--confronti", action="store_true",
                   help="banco C: altera valori a caso nel principale e misura quante alterazioni trova il motore di confronto")
    p.set_defaults(f=_banco)

    p = sub.add_parser("vetrina", help="pagina indice di tutti i casi analizzati (cartelle con caso.json ed esiti/)")
    p.add_argument("cartelle", nargs="+")
    p.add_argument("--out", default="index.html")
    p.add_argument("--titolo", default="BISSO — banco di prova")
    p.set_defaults(f=_vetrina)

    p = sub.add_parser("regia", help="genera la regia animata da una traccia")
    p.add_argument("traccia")
    p.add_argument("--out", default="regia.html")
    p.add_argument("--titolo", default="")
    p.set_defaults(f=_regia)

    p = sub.add_parser("doi", help="controlla un DOI su Crossref (esistenza, ritrattazioni)")
    p.add_argument("doi")
    p.add_argument("--cache", default="cache_fonti")
    p.add_argument("--email", default="")
    p.set_defaults(f=_doi)

    p = sub.add_parser("scheletro", help="morfometria dello scheletro: sezioni omologhe, Procrustes, TPS, PCA, filogenesi delle copie")
    p.add_argument("cartella", help="cartella con PDF o testi dei disciplinari")
    p.add_argument("--out", default="scheletro")
    p.add_argument("--titolo", default="Disciplinari di gara")
    p.add_argument("--filtro", default=r"disc|discipl|let|invito|all1|all\b|dis\b", help="espressione sul nome dei file da includere")
    p.add_argument("--rotazione", action="store_true", help="GPA completa con rotazione (sconsigliata: gli assi hanno significato)")
    p.add_argument("--banco", type=int, default=0, help="N mutazioni per documento e tipo (salto, doppione, inversione, omissione)")
    p.add_argument("--seme", type=int, default=7)
    p.set_defaults(f=_scheletro)

    p = sub.add_parser("schema", help="confronto di un documento con lo schema da cui dovrebbe derivare")
    p.add_argument("schema", help="file JSON dello schema (può indicare documento, fonti_file, precedente)")
    p.add_argument("--documento")
    p.add_argument("--fonte", action="append", help="nome=percorso di un documento fonte delle citazioni")
    p.add_argument("--precedente", help="versione precedente del documento (sintenia)")
    p.add_argument("--out")
    p.set_defaults(f=_schema)

    p = sub.add_parser("lab", help="laboratorio: morfometria con landmark, MP e ML con bootstrap, uscita dinamica e report")
    p.add_argument("--corpus", help="cartella dei documenti: analisi senza interfaccia")
    p.add_argument("--out", help="cartella degli esiti")
    p.add_argument("--filtro", default="")
    p.add_argument("--modello", default="anac",
                   help="id di un modello della libreria (anac-2017, piao-2022, ... vedi `bisso modelli`), una famiglia "
                        "(«ANAC bando tipo»), oppure «emerso»; abbreviazioni: anac, anac2017, anac2021, piao")
    p.add_argument("--bootstrap", type=int, default=200)
    p.add_argument("--partenze", type=int, default=5)
    p.add_argument("--seme", type=int, default=1)
    p.add_argument("--processi", type=int)
    p.add_argument("--senza-mp", action="store_true")
    p.add_argument("--senza-ml", action="store_true")
    p.add_argument("--senza-morfometria", action="store_true")
    p.add_argument("--senza-esterni", action="store_true")
    p.add_argument("--min-sezioni", type=int, default=None, help="sezioni riconosciute sotto cui un documento è escluso (6 per i bandi, 5 per i PIAO)")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--non-aprire", action="store_true")
    p.set_defaults(f=_lab)

    p = sub.add_parser("app", help="BISSO in una sola applicazione: avvio, fascicoli e corpus (anche senza argomenti: «bisso»)")
    p.add_argument("--cartella", default="casi_privati", help="cartella di lavoro dei fascicoli (esclusa da git)")
    p.add_argument("--out", help="cartella degli esiti dei corpus")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--non-aprire", action="store_true")
    p.set_defaults(f=_app)

    p = sub.add_parser("selezione", help="dN/dS delle clausole: obblighi cambiati nei punti che la famiglia tiene fermi")
    p.add_argument("corpus")
    p.add_argument("--modello", default="anac")
    p.add_argument("--filtro", default="")
    p.add_argument("--banco", type=int, default=0, help="prove del banco di mutazioni (0 = nessuna)")
    p.add_argument("--out")
    p.set_defaults(f=_selezione)

    p = sub.add_parser("modelli", help="elenca i modelli della libreria (distribuiti e tuoi)")
    p.add_argument("--json", action="store_true", help="stampa un modello per intero: bisso modelli --json piao-2022")
    p.add_argument("--importa", help="porta nella libreria uno schema di fascicolo o un modello JSON")
    p.add_argument("--categoria", default="altro", help="categoria del modello importato")
    p.add_argument("id", nargs="?")
    p.set_defaults(f=_modelli_cli)

    p = sub.add_parser("ruoli", help="cosa controlla BISSO per RTD, CISO e referente IA: norme, determinazioni, scadenze, modelli")
    p.add_argument("--ruolo", choices=["rtd", "ciso", "ia"], help="solo un ruolo")
    p.set_defaults(f=_ruoli)

    p = sub.add_parser("sentinella", help="scorre ANAC, Gazzetta Ufficiale, CSIRT Italia e CERT-AgID: dashboard dal vivo o report")
    p.add_argument("--scansiona", action="store_true", help="senza interfaccia: scansione, riepilogo e report.html")
    p.add_argument("--testi", action="store_true", help="crea ~/.bisso/sentinella_testi.json per cambiare i testi dell'interfaccia")
    p.add_argument("--giorni", type=int, default=7)
    p.add_argument("--parole", nargs="*", default=["disciplinare"], help="parole cercate negli avvisi ANAC")
    p.add_argument("--sorgenti", nargs="*", help="id delle sorgenti (predefinito: tutte, vedi dati/sentinella.json)")
    p.add_argument("--max-disciplinari", type=int, default=10)
    p.add_argument("--inventario", help="file con prodotti e fornitori, uno per riga: le voci che li nominano «ti riguardano»")
    p.add_argument("--contatto", default="", help="email da mettere nello User-Agent, per chi gestisce i siti")
    p.add_argument("--offline", action="store_true", help="solo dalla cache")
    p.add_argument("--out")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--non-aprire", action="store_true")
    p.set_defaults(f=_sentinella)

    p = sub.add_parser("gui", help="interfaccia locale: scegli documento principale, allegati e contorno")
    p.add_argument("--cartella", default="casi_privati", help="cartella di lavoro locale (esclusa da git)")
    p.add_argument("--porta", type=int, default=8765)
    p.add_argument("--non-aprire", action="store_true", help="non aprire il browser")
    p.add_argument("--caso", default=None, help="cartella (o caso.json) da precaricare nella pagina")
    p.set_defaults(f=_gui)

    argv = sys.argv[1:] if argv is None else argv
    if not argv or (argv[0].startswith("-") and argv[0] not in ("-h", "--help", "--version")):
        argv = ["app", *argv]                # «bisso» da solo (o con le opzioni dell'app) apre l'applicazione
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    sys.exit(main())

