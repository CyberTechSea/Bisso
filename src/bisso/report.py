"""Report statico (un solo file HTML, stampabile): percorso di revisione, tracciabilità, prove, riproducibilità."""
from __future__ import annotations

import html
import platform
from datetime import date
from pathlib import Path

from jinja2 import Environment

from . import __version__
from .ingest import normalizza
from .modello import TIPI


def _evid(contesto: str, citazione: str) -> str:
    q = normalizza(citazione)
    i = contesto.find(q)
    if i < 0:
        return html.escape(contesto)
    return html.escape(contesto[:i]) + "<mark>" + html.escape(contesto[i:i + len(q)]) + "</mark>" + html.escape(contesto[i + len(q):])


TEMPLATE = r"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BISSO · {{ caso.titolo }}</title>
<style>
:root{color-scheme:light dark;--bg:light-dark(#fbfaf7,#121619);--card:light-dark(#fff,#1b2125);--ink:light-dark(#1d2428,#e6e9ea);--mute:light-dark(#5d676d,#9aa5ab);--line:light-dark(#dcd8cf,#2d363b);--acc:light-dark(#0f5f73,#6cc3d5);--ko:light-dark(#b3261e,#ff7a70);--ok:light-dark(#1e7a46,#7fdb8a);--mark:light-dark(#ffe58a,#6b5a12)}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1000px;margin:0 auto;padding:28px 18px 70px}h1{font:600 27px/1.2 Georgia,serif;margin:4px 0}h2{font:600 19px/1.3 Georgia,serif;margin:38px 0 10px;padding-bottom:6px;border-bottom:1px solid var(--line)}
.sub{color:var(--mute);margin:0 0 16px}.kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:10px}.kpi div{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}
.kpi b{display:block;font:600 26px/1.1 ui-monospace,Menlo,monospace}.kpi span{color:var(--mute);font-size:13px}.kpi .r b{color:var(--ko)}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);font-size:14px}th,td{padding:7px 9px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{font-size:12px;color:var(--mute)}
td.n{text-align:right;font-family:ui-monospace,Menlo,monospace;white-space:nowrap}.crit{background:var(--ko);color:#fff;border-radius:3px;padding:1px 6px;font-size:12px}
.cop{color:var(--ok);font-weight:600}.nt{color:var(--ko);font-weight:600}.con{color:#b26a00;font-weight:600}
.ril{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;margin:10px 0}.ril h3{margin:4px 0;font-size:16px}
.tag{display:inline-block;font:600 11px/1 ui-monospace,Menlo,monospace;padding:4px 6px;border:1px solid var(--line);border-radius:4px;color:var(--mute);margin-right:4px}
.cit{font-size:13px;border-left:3px solid var(--line);padding:4px 10px;margin:6px 0;color:var(--mute)}mark{background:var(--mark);color:inherit}
.hm td{text-align:center;font-family:ui-monospace,Menlo,monospace}.note{font-size:13px;color:var(--mute)}code{font-size:13px}
@media print{.ril{break-inside:avoid}}
</style></head><body><main>
<p class="sub">BISSO {{ ver }} · {{ oggi }} · livello {{ imp.livello }}{% if imp.soglia is not none %} ≥ {{ imp.soglia }}{% endif %} · ancore (numeri e negazioni) {{ 'sì' if imp.ancore_numeriche else 'no' }}</p>
<h1>{{ caso.titolo }}</h1>
<p class="sub">{{ caso.modalita }} · {{ docs|length }} documenti. Un rilievo è verificato solo se ogni citazione esiste nel testo e ogni assenza è confermata. Nessun punteggio globale: le violazioni critiche non si compensano.</p>
<div class="kpi"><div class="r"><b>{{ rie.critici }}</b><span>vincoli critici nel documento principale</span></div><div class="r"><b>{{ rie.critici_altri_documenti }}</b><span>vincoli critici negli altri documenti del fascicolo</span></div><div><b>{{ rie.verificati }}/{{ rie.rilievi }}</b><span>rilievi verificati</span></div><div><b>{{ rie.osservazioni }}</b><span>osservazioni di terzi messe alla prova</span></div><div><b>{{ rie.fonti.get('conforme',0) }} · {{ rie.fonti.get('difforme',0) }} · {{ rie.fonti.get('non consultata',0) }}</b><span>controlli esterni: conformi · difformi · non consultati</span></div><div><b>{{ rie.respinti|length }}</b><span>proposte respinte (prove inesistenti)</span></div></div>

<h2>Documenti e ruoli</h2>
<div class="scroll"><table><tr><th>Id</th><th>Documento</th><th>Ruolo</th><th class="n">Pagine</th><th>Note</th></tr>
{% for k, d in docs.items() %}<tr><td><code>{{ k }}</code></td><td>{{ d.titolo }}</td><td>{{ ruoli_nomi.get(caso.ruolo(k), caso.ruolo(k)) }}{% if caso.documenti[k].get('versione_di') %} di <code>{{ caso.documenti[k].versione_di }}</code>{% endif %}</td><td class="n">{{ d.pagine|length }}</td><td>{% if ris.ocr.get(k) %}testo da OCR (p. {{ ris.ocr[k]|join(', ') }}){% endif %}</td></tr>{% endfor %}</table></div>

<h2>Percorso di revisione</h2>
<p class="note">Ordine consigliato: prima i vincoli critici verificati, poi per gravità e tipo. I respinti sono in fondo: le loro prove non esistono nel testo. Ogni rilievo appartiene al documento della sua prima prova (l'affermazione messa in discussione).</p>
{% for nome_gruppo, gruppo in gruppi %}{% if gruppo %}<h3 style="margin:18px 0 6px">{{ nome_gruppo }} <span class="note">({{ gruppo|length }})</span></h3>
<div class="scroll"><table><tr><th>#</th><th>Rilievo</th><th>Tipo</th><th>Gravità</th><th>Esito</th></tr>
{% for r in gruppo %}<tr><td class="n">{{ loop.index }}</td><td><a href="#{{ r.id }}"><b>{{ r.id }}</b></a> {{ r.titolo }}</td><td>{{ tipi[r.tipo].etichetta }}</td><td>{{ r.gravita }}</td>
<td>{% if r.critico %}<span class="crit">critico</span>{% elif r.verificato and not r.principale and r.certezza == 'alta' and tipi[r.tipo].critico %}<span class="crit" style="opacity:.75">critico nel fascicolo</span>{% elif r.verificato %}verificato{% elif r.fonte == 'esterna' %}fonte esterna{% else %}respinto{% endif %}{% if r.certezza != 'alta' and r.verificato %} · da verificare{% endif %}{% if r.esterne %} · fonte esterna{% endif %}{% if cp and cp.per_rilievo.get(r.id) == 'fragile' %} · <span class="nt">prova fragile</span>{% elif cp and cp.per_rilievo.get(r.id) == 'robusta' %} · controprova ✓{% endif %}</td></tr>{% endfor %}
</table></div>{% endif %}{% endfor %}

{% if celle %}<h2>Tracciabilità dei requisiti</h2>
<div class="scroll"><table class="hm"><tr><th style="text-align:left">Requisito</th>{% for d in req_docs %}<th>{{ d }}</th>{% endfor %}</tr>
{% for q in caso.requisiti %}<tr><td style="text-align:left;font-family:inherit"><b>{{ q.id }}</b> {{ q.titolo }}{% if not q.get('obbligatorio', True) %} <span class="note">(facoltativo)</span>{% endif %}</td>
{% for d in req_docs %}{% set c = celle.get((q.id, d)) %}<td>{% if c %}<span class="{{ {'coperto':'cop','non trovato':'nt','contraddetto':'con'}[c.stato] }}" title="{{ c.citazione.testo if c.citazione else '' }}">{{ c.stato }}</span>{% else %}—{% endif %}</td>{% endfor %}</tr>{% endfor %}
</table></div><p class="note">coperto = una formulazione attesa è nel testo · non trovato = nessuna formulazione attesa, da leggere · contraddetto = un rilievo verificato lo smentisce.</p>{% endif %}

<h2>Documenti collegati da rilievi verificati</h2>
<div class="scroll"><table class="hm"><tr><th></th>{% for b in docs %}<th>{{ b }}</th>{% endfor %}</tr>
{% for a in docs %}<tr><th>{{ a }}</th>{% for b in docs %}{% set k = (a,b) if a <= b else (b,a) %}{% set n = (matdoc.get(k) or [])|length %}<td style="background:color-mix(in srgb, var(--acc) {{ [n*12,70]|min }}%, transparent)" title="{{ (matdoc.get(k) or [])|join(', ') }}">{{ n or '' }}</td>{% endfor %}</tr>{% endfor %}
</table></div><p class="note">Diagonale: rilievi interni a un documento. Fuori diagonale: rilievi che mettono in relazione due documenti. Passa il puntatore su una cella per gli identificativi.</p>

<h2>Rilievi e prove</h2>
{% for r in percorso %}<div class="ril" id="{{ r.id }}"><span class="tag">{{ r.id }}</span><span class="tag">{{ tipi[r.tipo].etichetta }}</span><span class="tag">{{ r.gravita }}</span><span class="tag">{{ r.origine }}</span>{% if r.certezza != 'alta' %}<span class="tag">da verificare</span>{% endif %}{% if r.critico %}<span class="crit">critico</span>{% endif %}
<h3>{{ r.titolo }}</h3><p>{{ r.spiegazione }}</p>{% if r.nota_esterna %}<p class="note">{{ r.nota_esterna }}</p>{% endif %}
{% for e in r.esterne %}<div class="cit">⇄ <b>{{ e.fonte }}</b> · {{ e.identificativo }} · {{ e.esito }} · consultata {{ e.consultata }}{% if e.via %} ({{ e.via }}){% endif %}{% if e.url %} · <a href="{{ e.url }}">fonte</a>{% endif %}</div>{% endfor %}
{% for c in r.citazioni %}<div class="cit"><b>{{ docs[c.doc].titolo if c.doc in docs else c.doc }}</b>{% if c.trovata %}{% if docs[c.doc].pagine|length > 1 %} · p. {{ c.pagina }}{% endif %} · {{ c.algoritmo }}{% if c.punteggio < 1 %} {{ '%.3f'|format(c.punteggio) }}{% endif %}<br>{{ evid(c.contesto, c.testo)|safe }}{% else %} · <span class="nt">non trovata</span>{% if not c.ancora_numerica %} (numeri diversi){% endif %}<br>«{{ c.testo }}»{% if c.quasi %}<br>più simile: «{{ c.quasi }}»{% endif %}{% endif %}</div>{% endfor %}
{% for a in r.assenze %}<div class="cit">{{ '∅' if a.confermata else '!' }} «{{ a.termine }}» {{ 'non compare' if a.confermata else 'compare' }} in {{ a.doc }}</div>{% endfor %}</div>{% endfor %}

{% if fonti_agg %}<h2>Fonti esterne consultate</h2>
<p class="note">Ogni controllo su norme, cataloghi e bibliografia, anche quelli andati a buon fine. Verso l'esterno escono solo identificativi (CELEX, URN, nomi scientifici, DOI), mai il testo. Le risposte restano in cache con la data: l'analisi si ripete offline.</p>
<div class="scroll"><table><tr><th>Fonte</th><th>Identificativo</th><th>Esito</th><th>Stato</th><th>Documenti</th><th>Consultata</th></tr>
{% for x in fonti_agg %}<tr><td>{{ x.fonte }}</td><td>{% if x.url %}<a href="{{ x.url }}">{{ x.identificativo }}</a>{% else %}{{ x.identificativo }}{% endif %}</td><td>{{ x.esito }}{% if x.dettaglio %}<br><span class="note">{{ x.dettaglio }}</span>{% endif %}</td><td><span class="{{ {'conforme':'cop','difforme':'nt','non consultata':'con'}.get(x.stato,'') }}">{{ x.stato }}</span></td><td>{{ x.docs|join(', ') }}</td><td>{{ x.consultata[:10] }}{% if x.via %} · {{ x.via }}{% endif %}</td></tr>{% endfor %}</table></div>{% endif %}

{% if cp %}<h2>Controprova sul documento originale</h2>
<p class="note">I risultati sono stati rimessi a confronto con i file originali per una seconda strada: impronta sha256 ricalcolata, testo riestratto con un estrattore indipendente, ogni citazione e ogni assenza ricercata di nuovo. Una prova ritrovata da entrambe le letture è robusta; una prova che la seconda lettura non ritrova dipende dall'estrazione e va guardata sull'originale.</p>
<div class="kpi"><div><b>{{ cpr.confermate }}/{{ cpr.citazioni }}</b><span>citazioni confermate alla lettera</span></div><div><b>{{ cpr.con_tolleranza }}</b><span>confermate con tolleranza (differenze di estrazione)</span></div><div class="{{ 'r' if cpr.non_ritrovate else '' }}"><b>{{ cpr.non_ritrovate }}</b><span>non ritrovate dalla seconda lettura</span></div><div><b>{{ cpr.assenze_confermate }}/{{ cpr.assenze }}</b><span>assenze confermate</span></div><div class="{{ 'r' if cpr.file_cambiati else '' }}"><b>{{ cpr.file_cambiati|length }}</b><span>file cambiati dopo l'analisi</span></div></div>
<div class="scroll"><table><tr><th>Documento</th><th>Seconda lettura</th><th>Impronta</th></tr>{% for k, v in cp.estrattori.items() %}<tr><td><code>{{ k }}</code></td><td>{{ v[1] }}</td><td>{{ 'uguale' if cp.impronte[k].uguale else 'CAMBIATA' }} · <code>{{ cp.impronte[k].ora[:16] }}</code></td></tr>{% endfor %}</table></div>
{% set fragili = cp.prove|selectattr('esito','in',['non ritrovata','smentita'])|list %}{% if fragili %}<h3 style="margin:14px 0 6px">Prove da guardare sull'originale</h3><div class="scroll"><table><tr><th>Rilievo</th><th>Documento</th><th>Prova</th><th>Esito</th></tr>{% for x in fragili %}<tr><td>{{ x.rilievo }}</td><td><code>{{ x.doc }}</code></td><td>«{{ x.testo }}»</td><td><span class="nt">{{ x.esito }}</span></td></tr>{% endfor %}</table></div>{% endif %}{% endif %}

{% if ris.errata %}<h2>Errata corrige: correzioni dichiarate</h2><div class="scroll"><table><tr><th>Voce</th><th>Correzione</th><th>Testo nuovo presente</th><th>Testo vecchio ancora presente</th><th>Esito</th></tr>
{% for e in ris.errata %}<tr><td>{{ e.id }}</td><td>{{ e.titolo }}</td><td>{{ '—' if e.nuovo_trovato is none else ('sì' if e.nuovo_trovato else 'no') }}</td><td>{{ 'sì' if e.vecchio_presente else 'no' }}</td><td><span class="{{ 'cop' if e.applicata else 'nt' }}">{{ 'applicata' if e.applicata else 'non applicata' }}</span></td></tr>{% endfor %}</table></div>{% endif %}

{% if ris.medie %}<h2>Medie complessive e numerosità</h2><p class="note">Per ogni media complessiva: le numerosità dei sottogruppi compatibili con i valori arrotondati (estensione di GRIM ai dati aggregati).</p><div class="scroll"><table><tr><th>Media</th><th>Valore</th><th>Sottogruppi</th><th>Dichiarati</th><th>Esito</th><th>Compatibili (n ≤ 2× dichiarato)</th></tr>
{% for m in ris.medie %}<tr><td>{{ m.titolo }}</td><td class="n">{{ m.complessiva[0] }}</td><td class="n">{{ m.parti|map('first')|join(' · ') }}</td><td class="n">{{ m.dichiarati|join('+') }}</td><td><span class="{{ 'cop' if 'compatibile' in m.esito and 'NON' not in m.esito else 'nt' }}">{{ m.esito }}</span></td><td class="n">{{ comp[m.id] }}</td></tr>{% endfor %}</table></div>{% endif %}

{% if ris.confronti %}<h2>Motore di confronto</h2>
<p class="note">{{ ris.confronti.affermazioni }} affermazioni estratte (importi, date, durate, quantità, conteggi, versioni, parametri);
{{ ris.confronti.coppie }} coppie con la stessa voce confrontate. Le coppie escluse avevano soggetti, atti o periodi diversi;
le «discordi deboli» hanno voci troppo brevi per dare l'allarme e restano solo nel conteggio.</p>
{% if ris.confronti.valori_principale %}<p class="note"><b>Verificabilità per confronto:</b> {{ ris.confronti.con_riscontro }} valori
del documento principale su {{ ris.confronti.valori_principale }} trovano un riscontro concorde in un altro documento.
Gli altri compaiono una volta sola nel fascicolo: il confronto tra documenti non può né confermarli né smentirli.</p>{% endif %}
<table><tr><th>Grandezza</th><th>Affermazioni</th><th>Coppie</th><th>Concordi</th><th>Discordi</th><th>Discordi deboli</th><th>Escluse</th></tr>
{% for t, v in ris.confronti.per_tipo.items() %}<tr><td>{{ t }}</td><td>{{ v.affermazioni }}</td><td>{{ v.coppie }}</td><td>{{ v.concordi }}</td><td>{{ v.discordi }}</td><td>{{ v['discordi deboli'] }}</td><td>{{ v.escluse }}</td></tr>{% endfor %}</table>
{% endif %}
{% if ris.versioni %}<h2>Registro delle modifiche tra versioni</h2>
{% for v in ris.versioni %}<p class="note"><code>{{ v.da }}</code> → <code>{{ v.a }}</code>: {{ v.modifiche|length }} frasi cambiate ({{ v.modifiche|selectattr('tipo','equalto','aggiunta')|list|length }} aggiunte, {{ v.modifiche|selectattr('tipo','equalto','tolta')|list|length }} tolte, {{ v.modifiche|rejectattr('tipo','in',['aggiunta','tolta'])|list|length }} modificate). Le frasi uguali non compaiono.</p>
<details><summary>Mostra le modifiche</summary><div class="scroll"><table><tr><th>Tipo</th><th>Prima</th><th>Dopo</th></tr>{% for m in v.modifiche %}<tr><td>{{ m.tipo }}</td><td style="font-size:13px">{{ m.prima|truncate(400) }}</td><td style="font-size:13px">{{ m.dopo|truncate(400) }}</td></tr>{% endfor %}</table></div></details>{% endfor %}{% endif %}

{% if conti %}<h2>Somme ricalcolate</h2><div class="scroll"><table><tr><th>Somma</th><th>Calcolato</th><th>Dichiarato</th><th>Esito</th></tr>
{% for c in conti %}<tr><td>{{ c.titolo }}</td><td class="n">{{ '{:,.2f}'.format(c.calcolato) }}</td><td class="n">{{ '{:,.2f}'.format(c.dichiarato[1]) }}</td><td>{{ c.esito }}</td></tr>{% endfor %}</table></div>{% endif %}

<h2>Riproducibilità</h2>
<div class="scroll"><table><tr><th>Documento</th><th>File</th><th>Impronta sha256</th></tr>{% for k, d in docs.items() %}<tr><td>{{ k }} · {{ d.titolo }}</td><td><code>{{ d.percorso.name }}</code></td><td><code>{{ sha[k][:16] }}…</code></td></tr>{% endfor %}</table></div>
<p class="note">BISSO {{ ver }} · Python {{ py }} · la traccia completa degli eventi (traccia.jsonl) e i risultati (risultati.json) accompagnano questo report. Stessi file, stessa versione, stesse impostazioni: stessi esiti.</p>
<h2>Limiti</h2><p class="note">La verifica garantisce che le prove esistono nel testo, non che l'interpretazione sia corretta. «Non trovato» non significa «assente». I test statistici sono domande per gli autori, non accuse. Non è un parere legale.</p>
</main></body></html>"""


def scrivi(out: Path, ris) -> Path:
    import hashlib
    env = Environment(autoescape=True)
    req_docs = []
    for (q, d) in ris.celle:
        if d not in req_docs:
            req_docs.append(d)
    sha = {k: hashlib.sha256(d.percorso.read_bytes()).hexdigest() for k, d in ris.docs.items()}
    from .modello import RUOLI
    perc = ris.percorso
    gruppi = [("Documento principale e allegati", [r for r in perc if r.principale and r.tipo != "osservazione"]),
              ("Altri documenti del fascicolo (riferimenti, versioni, contorno)", [r for r in perc if not r.principale and r.tipo != "osservazione"]),
              ("Osservazioni di terzi messe alla prova dei documenti", [r for r in perc if r.tipo == "osservazione"])]
    agg = {}
    for c in ris.consultazioni:
        k = (c["fonte"], c["identificativo"], c["stato"], c["esito"])
        x = agg.setdefault(k, dict(c, docs=[]))
        if c.get("doc") and c["doc"] not in x["docs"]:
            x["docs"].append(c["doc"])
    ordine = {"difforme": 0, "non consultata": 1, "conforme": 2}
    comp = {m.id: (", ".join("+".join(map(str, x)) for x in m.compatibili
                            if sum(x) <= 2 * sum(m.dichiarati or [10]))[:140] or "nessuna") for m in ris.medie}
    fonti_agg = sorted(agg.values(), key=lambda x: (ordine.get(x["stato"], 3), x["fonte"], x["identificativo"]))
    Path(out).write_text(env.from_string(TEMPLATE).render(
        caso=ris.caso, imp=ris.impostazioni, docs=ris.docs, rie=ris.riepilogo(), percorso=ris.percorso,
        celle=ris.celle, req_docs=req_docs, gruppi=gruppi, fonti_agg=fonti_agg, comp=comp, cp=ris.controprova,
        cpr=ris.controprova.riepilogo() if ris.controprova else {}, ris=ris, ruoli_nomi=RUOLI, matdoc=ris.matrice_doc, conti=ris.conti, tipi=TIPI, evid=_evid,
        sha=sha, ver=__version__, oggi=date.today().strftime("%d/%m/%Y"), py=platform.python_version()), encoding="utf-8")
    return Path(out)
