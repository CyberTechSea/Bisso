"""Interfaccia di ingresso locale: `bisso gui`.

Una pagina servita solo su 127.0.0.1 dove l'utente sceglie il documento principale, gli allegati e il
materiale di contorno, assegna o corregge i ruoli, sceglie rigore e controlli (interni e su fonti esterne),
lancia l'analisi e apre report e regia. I file restano sulla macchina: vengono copiati in una cartella di
lavoro locale (per impostazione casi_privati/, esclusa da git). Verso l'esterno escono solo gli identificativi
che i rilevatori interrogano (CELEX, URN, nomi scientifici, DOI), e solo se l'utente non sceglie «solo cache».
"""
from __future__ import annotations

import json
import mimetypes
import re
import threading
import time
import webbrowser
from datetime import datetime
from email.parser import BytesParser
from email.policy import HTTP
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from .modello import RUOLI
from .rilevatori import DESCRIZIONI

from .ingest import LINGUAGGI, NOMI_CODICE

class _Bus:
    """Coda degli eventi per la console dinamica: ogni evento della traccia riceve un numero d'ordine."""
    def __init__(self, tetto: int = 20000):
        self.ev: list[dict] = []
        self.base = 0
        self.tetto = tetto
        self.cv = threading.Condition()

    def metti(self, e: dict):
        with self.cv:
            self.ev.append({**e, "seq": self.base + len(self.ev), "ora": time.time()})
            if len(self.ev) > self.tetto:
                taglio = len(self.ev) - self.tetto
                del self.ev[:taglio]
                self.base += taglio
            self.cv.notify_all()

    def dopo(self, n: int, attesa: float = 15.0) -> list[dict]:
        with self.cv:
            if self.base + len(self.ev) <= n:
                self.cv.wait(attesa)
            return self.ev[max(n - self.base, 0):]

    @property
    def prossimo(self) -> int:
        with self.cv:
            return self.base + len(self.ev)


BUS = _Bus()


def _sintesi(e: dict) -> dict:
    """Solo i campi brevi: la console mostra cosa succede, non i testi interi."""
    out = {}
    for k, v in e.items():
        if isinstance(v, str) and len(v) > 160:
            v = v[:157] + "…"
        elif isinstance(v, list) and len(v) > 12:
            v = v[:12]
        out[k] = v
    return out


FORMATI = (".pdf", ".docx", ".md", ".txt") + tuple(LINGUAGGI)
MAX_BYTES = 400 * 1024 * 1024

PAGINA = r"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BISSO · nuova analisi</title>
<style>
:root{color-scheme:light dark;--bg:light-dark(#f6f4ef,#0f1417);--card:light-dark(#fff,#172026);--ink:light-dark(#1b2327,#e3e8ea);--mute:light-dark(#5f6a70,#93a2a9);--line:light-dark(#dcd7cc,#2a363c);--acc:light-dark(#0f5f73,#5ccbe0);--ko:light-dark(#b3261e,#ff7a70);--ok:light-dark(#1e7a46,#7fdb8a)}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:26px 18px 80px}h1{font:600 26px/1.2 Georgia,serif;margin:0}h2{font:600 17px/1.3 Georgia,serif;margin:0 0 10px}
.sub{color:var(--mute);margin:6px 0 20px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:14px}
.drop{border:1.5px dashed var(--line);border-radius:10px;padding:14px;text-align:center;cursor:pointer;transition:.15s}.drop:hover,.drop.on{border-color:var(--acc);background:color-mix(in srgb,var(--acc) 7%,transparent)}
.drop b{display:block;font-size:15px}.drop span{color:var(--mute);font-size:13px}.drop input{display:none}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:6px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}th{font-size:12px;color:var(--mute)}
select,input[type=text],input[type=email],textarea{font:inherit;color:inherit;background:transparent;border:1px solid var(--line);border-radius:7px;padding:5px 7px;width:100%}
textarea{min-height:90px;font:13px/1.45 ui-monospace,Menlo,monospace}
.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:6px 0}.row label{font-size:14px}
.chk{display:flex;gap:8px;align-items:flex-start;font-size:14px;margin:5px 0}.chk input{margin-top:3px}.ext{font-size:11px;font-family:ui-monospace,Menlo,monospace;color:var(--acc);border:1px solid var(--acc);border-radius:4px;padding:0 4px;margin-left:4px}
button{font:600 15px system-ui;padding:10px 18px;border-radius:9px;border:0;background:var(--acc);color:light-dark(#fff,#062026);cursor:pointer}button:disabled{opacity:.5;cursor:wait}
button.sec{background:transparent;color:var(--acc);border:1px solid var(--acc)}
.note{font-size:13px;color:var(--mute)}.x{background:none;border:0;color:var(--ko);font-size:16px;padding:0 6px;cursor:pointer}
.kpi{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:12px 0}.kpi div{border:1px solid var(--line);border-radius:10px;padding:10px}.kpi b{display:block;font:600 24px ui-monospace,Menlo,monospace}.kpi span{font-size:12px;color:var(--mute)}
#esito{display:none}.err{color:var(--ko)}code{font-size:13px}
#console{display:none;background:#071014;color:#cfe3e8;border-color:#1d3138}#console h2{color:#e3eef0;display:flex;justify-content:space-between;align-items:center}
#console .stato{font:12px ui-monospace,Menlo,monospace;color:#5ccbe0}.cnt{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;margin:8px 0 10px}
.cnt div{border:1px solid #1d3138;border-radius:8px;padding:6px 9px}.cnt b{display:block;font:600 20px/1.1 ui-monospace,Menlo,monospace;color:#e3eef0;transition:color .3s}.cnt b.vivo{color:#5ccbe0}.cnt span{font-size:11px;color:#7d929c}
.fasi{display:flex;gap:3px;margin:6px 0 10px}.fasi i{flex:1;height:5px;border-radius:3px;background:#1a2b31;transition:background .4s}.fasi i.on{background:#5ccbe0}.fasi i.ko{background:#ff7a70}
#attivita{width:100%;height:46px;display:block;margin-bottom:4px}.leg{display:flex;flex-wrap:wrap;gap:4px 12px;align-items:center;font-size:11px;color:#7d929c;margin:0 0 8px}.leg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px;vertical-align:-1px}.leg button{margin-left:auto;background:#0e1c21;color:#cfe3e8;border:1px solid #1d3138;border-radius:6px;padding:2px 9px;font-size:11px;cursor:pointer}.leg button.on{border-color:#5ccbe0;color:#5ccbe0}
#log{height:300px;overflow:auto;font:12px/1.55 ui-monospace,Menlo,monospace;border-top:1px solid #1d3138;padding-top:6px;scroll-behavior:smooth}
#log div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;animation:entra .25s ease-out}#log .t{color:#4f6670;display:inline-block;width:74px}#log .k{display:inline-block;width:160px;font-weight:600}
.k-documento,.k-testo{color:#9ab6ff}.k-cerca{color:#5ccbe0}.k-cerca.no{color:#ff7a70}.k-rilievo{color:#ffb547}.k-esito{color:#7fdb8a}.k-esito.crit{color:#ff7a70}.k-fonte,.k-consultazione{color:#c79bff}.k-controprova,.k-controprova_doc,.k-controprova_fine{color:#e8d97a}
.k-scheletro_doc,.k-scheletro_gpa,.k-scheletro_allineamento,.k-scheletro_morfospazio,.k-scheletro_filogenesi{color:#f29ad8}.k-avvio,.k-fine{color:#fff}
@keyframes entra{from{opacity:0;transform:translateX(-6px)}to{opacity:1}}
.filtri{display:flex;gap:6px;flex-wrap:wrap;font-size:12px}.filtri label{display:flex;gap:4px;align-items:center;color:#93a2a9}
.nav{display:flex;gap:14px;align-items:center;font:600 13px ui-monospace,Menlo,monospace;margin:0 0 10px}.nav a{color:var(--acc);text-decoration:none}.nav b{color:inherit}
</style></head><body><main>
<nav class="nav"><a href="/">BISSO</a><b>Fascicolo</b><a href="/corpus">Corpus</a><a href="/guida" target="_blank">Guida</a></nav>
<p class="sub" style="margin:0 0 4px">BISSO __VER__ · in locale su questa macchina</p>
<h1>Nuova analisi di coerenza</h1>
<p class="sub">Scegli il documento da verificare, i suoi allegati e il materiale di contorno. I file restano su questo computer; le fonti esterne ricevono solo identificativi (atti, nomi di specie, DOI).</p>

<div class="grid">
 <label class="drop card" data-ruolo="principale"><b>Documento principale</b><span>l'oggetto della verifica: relazione, contratto, capitolato, manoscritto, codice</span><input type="file" accept="__ACCEPT__"></label>
 <label class="drop card" data-ruolo="allegato"><b>Allegati</b><span>parti integranti: errata, appendici, tabelle, offerte, codice sorgente e requisiti</span><input type="file" multiple accept="__ACCEPT__"></label>
 <label class="drop card" data-ruolo="contorno"><b>Materiale di contorno</b><span>corrispondenza, osservazioni, versioni precedenti, atti collegati, norme e piani di riferimento</span><input type="file" multiple accept="__ACCEPT__"></label>
</div>

<div class="card" id="pre" style="display:none;border-color:var(--acc)"><h2>Caso precaricato</h2><p id="pret"></p>
 <p class="note">I documenti del caso sono già in tabella con i loro ruoli: puoi cambiarli, toglierne qualcuno o aggiungere altri file dalle caselle qui sopra. Il caso include anche i rilievi impostati, le errata e le medie da ricontrollare.</p></div>

<div class="card"><h2>Fascicolo</h2>
 <table id="tab"><tr><th>File</th><th>Id</th><th>Ruolo</th><th>Versione di</th><th></th></tr></table>
 <p class="note" id="vuoto">Nessun file scelto. In alternativa, analizza un caso già preparato: <input type="text" id="caso" placeholder="percorso di una cartella con caso.json" style="width:min(420px,100%)"></p>
 <p class="note">Ruoli: «principale» e «allegato» determinano i vincoli critici; «versione precedente» attiva il registro delle modifiche; «riferimento» (norme, piani, capitolati) e «contorno» (corrispondenza, osservazioni di terzi) servono da controprova.</p>
</div>

<div class="grid">
 <div class="card"><h2>Rigore del confronto</h2>
  <div class="row"><label for="liv">Livello</label><select id="liv">
   <option value="identico">Identico · stringa esatta</option><option value="normalizzato" selected>Normalizzato · tipografia e spazi</option>
   <option value="tollerante">Tollerante · allineamento di Sellers</option><option value="parafrasi">Parafrasi · Jaccard su 5-grammi</option></select></div>
  <div class="row"><label for="sog">Soglia</label><input id="sog" type="range" min="0.5" max="1" step="0.01" value="0.92" style="flex:1"><b id="sogv">predefinita</b></div>
  <label class="chk"><input type="checkbox" id="anc" checked><span>Ancore: numeri e negazioni citati devono coincidere</span></label>
 </div>
 <div class="card"><h2>Fonti esterne</h2>
  <label class="chk"><input type="radio" name="rete" value="online" checked><span>Consulta le fonti (EUR-Lex Cellar, Normattiva, WoRMS, Crossref) e conserva le risposte con la data</span></label>
  <label class="chk"><input type="radio" name="rete" value="offline"><span>Solo cache: nessuna richiesta in rete (analisi ripetibile, controlli mancanti segnalati come «non consultati»)</span></label>
  <div class="row"><label for="mail">Email per Crossref (facoltativa)</label><input id="mail" type="email" placeholder="nome@ente.it"></div>
 </div>
</div>

<div class="card"><h2>Controlli</h2><div class="grid" id="ril" style="gap:2px 18px"></div></div>

<div class="card"><h2>Requisiti da tracciare <span class="note">(facoltativo)</span></h2>
 <p class="note">Una riga per requisito: <code>ID | titolo | formulazione attesa nel documento principale</code>. Aggiungi <code>| facoltativo</code> in fondo per un requisito non vincolante.</p>
 <textarea id="req" placeholder="R1 | Verifica in situ della distribuzione | Verifica in situ della distribuzione della fanerogama"></textarea>
</div>

<div class="row"><button id="vai">Avvia l'analisi</button><span class="note" id="stato"></span></div>

<div class="card" id="console"><h2><span>Console dinamica</span><span class="stato" id="cstato">in attesa</span></h2>
 <div class="fasi" id="fasi"></div>
 <div class="cnt" id="cnt"></div>
 <canvas id="attivita" role="img" aria-label="Attività del motore negli ultimi 15 secondi"></canvas>
 <div class="leg" id="leg"><span title="Ogni barra conta gli eventi del motore in un quarto di secondo; la barra più a destra è adesso, quella più a sinistra 15 secondi fa. L'altezza è relativa al picco visibile.">Barre: eventi ogni ¼ s negli ultimi 15 s (destra = adesso) ·</span></div>
 <div class="filtri" id="cfil"></div>
 <div id="log"></div>
 <p class="note">Ogni riga è un evento reale del motore, nell'ordine in cui accade: lettura dei documenti, ricerca delle citazioni nel testo, rilievi, fonti esterne, controprova. È la stessa traccia che la regia rigioca dopo.</p></div>

<div class="card"><h2>Morfometria dello scheletro <span class="note">(disciplinari di gara)</span></h2>
 <p class="note">Una cartella di disciplinari (PDF o testo): le sezioni sono riconosciute come punti omologhi del bando tipo ANAC, allineate con Procrustes; ne escono il morfospazio, le deformazioni TPS, la filogenesi delle copie e le anomalie di numerazione.</p>
 <div class="row"><input type="text" id="skc" placeholder="percorso della cartella dei disciplinari" style="flex:1"><button id="skv" class="sec">Analizza la struttura</button></div>
 <p class="note" id="sks"></p></div>

<div class="card" id="esito"><h2>Esito</h2>
 <div id="schbox" style="display:none;margin:0 0 10px"><label style="display:block;font-size:13px;color:var(--mute)">Modello della libreria con cui confrontare il documento principale</label>
 <div class="row"><select id="modsch" style="flex:1"></select><button id="vaiS">Confronta</button></div><div id="schesito" class="sub"></div></div><div class="kpi" id="kpi"></div>
 <div class="row"><button id="apriR" class="sec">Apri il report</button><button id="apriG">Apri la regia</button><button id="apriS" class="sec" title="Il documento principale confrontato con un modello della libreria: sezioni ed elementi attesi, con l'obbligo da cui vengono">Confronta con un modello</button><button id="apriC" class="sec" title="Il documento principale messo a confronto con un corpus di documenti dello stesso tipo: morfospazio, parentele, brani in comune">Collocalo in un corpus</button></div>
 <p class="note" id="dove"></p></div>
</main>
<script>
const RIL=__RIL__, RUOLI=__RUOLI__;const $=s=>document.querySelector(s);let files=[];
$('#ril').innerHTML=Object.entries(RIL).map(([k,[t,ext]])=>`<label class="chk"><input type="checkbox" value="${k}" checked><span>${t}${ext?'<span class="ext">fonte esterna</span>':''}</span></label>`).join('');
$('#sog').oninput=()=>$('#sogv').textContent=(+$('#sog').value).toFixed(2).replace('.',',');
function slug(n){return n.replace(/\.[^.]+$/,'').toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g,'_').replace(/^_|_$/g,'').slice(0,28)||'doc'}
let PRE=null,CARTELLA=null;
$('#vaiS').onclick=async()=>{$('#schesito').textContent='confronto in corso…';try{const r=await fetch('/fascicolo/schema',{method:'POST',body:JSON.stringify({caso:CARTELLA,modello:$('#modsch').value})});const j=await r.json();if(!r.ok)throw new Error(j.errore);
 $('#schesito').innerHTML=`${j.elementi} elementi · ${j.titolo} in un titolo · ${j.testo} solo nel testo · ${j.assenti} assenti · <a href="${j.pagina}" target="_blank">apri il confronto</a>`;window.open(j.pagina)}catch(x){$('#schesito').textContent=x.message}};
fetch('/caso'+location.search).then(r=>r.json()).then(c=>{if(!c||!c.documenti)return;PRE=c;$('#pre').style.display='block';
 $('#pret').innerHTML='<b>'+c.titolo+'</b> · <code>'+c.cartella+'</code> · '+c.n_rilievi+' rilievi impostati, '+c.n_errata+' errata, '+c.n_medie+' medie';
 files=c.documenti.map(d=>({pre:true,file:{name:d.nome,size:d.bytes},id:d.id,ruolo:d.ruolo,di:d.versione_di||''}));
 $('#req').value=c.requisiti||'';$('#caso').value=c.cartella;
 if(c.rilevatori&&c.rilevatori.length)document.querySelectorAll('#ril input').forEach(x=>x.checked=c.rilevatori.includes(x.value));
 if(c.offline)document.querySelector('[name=rete][value=offline]').checked=true;
 $('#vai').textContent="Avvia l'analisi del caso";disegna()});
function disegna(){const t=$('#tab');t.querySelectorAll('tr.f').forEach(r=>r.remove());$('#vuoto').style.display=files.length?'none':'';
 const princ=files.filter(f=>f.ruolo==='principale').map(f=>f.id);
 files.forEach((f,i)=>{const tr=document.createElement('tr');tr.className='f';
  tr.innerHTML=`<td>${f.file.name}<br><span class="note">${(f.file.size/1048576).toFixed(1)} MB</span></td><td><input type="text" value="${f.id}"></td>
  <td><select>${Object.entries(RUOLI).map(([k,v])=>`<option value="${k}" ${k===f.ruolo?'selected':''}>${k.replace('_',' ')}</option>`).join('')}</select></td>
  <td><select ${f.ruolo==='versione_precedente'?'':'disabled'}><option value="">—</option>${princ.map(p=>`<option ${p===f.di?'selected':''}>${p}</option>`).join('')}</select></td><td><button class="x" title="Togli">✕</button></td>`;
  const [idI,rS,vS,x]=tr.querySelectorAll('input,select,select,button');
  if(f.pre)idI.readOnly=true;
  idI.onchange=()=>{f.id=slug(idI.value)||f.id;disegna()};rS.onchange=()=>{if(rS.value==='principale')files.forEach(x=>{if(x!==f&&x.ruolo==='principale')x.ruolo='allegato'});f.ruolo=rS.value;if(f.ruolo==='versione_precedente'&&!f.di)f.di=princ[0]||'';disegna()};
  vS.onchange=()=>f.di=vS.value;x.onclick=()=>{files.splice(i,1);disegna()};t.appendChild(tr)})}
document.querySelectorAll('.drop').forEach(z=>{const inp=z.querySelector('input'),ruolo=z.dataset.ruolo;
 const add=fl=>{for(const f of fl){if(ruolo==='principale')files=files.filter(x=>x.ruolo!=='principale');let id=slug(f.name),n=2;while(files.some(x=>x.id===id))id=slug(f.name)+'_'+n++;files.push({file:f,id,ruolo,di:''})}disegna()};
 inp.onchange=()=>add(inp.files);z.ondragover=e=>{e.preventDefault();z.classList.add('on')};z.ondragleave=()=>z.classList.remove('on');
 z.ondrop=e=>{e.preventDefault();z.classList.remove('on');add(e.dataTransfer.files)}});
// ---------------- console dinamica
const FASI=[['avvio','avvio'],['documento','lettura'],['cerca','citazioni'],['rilievo','rilievi'],['fonte','fonti'],['controprova_doc','controprova'],['scheletro_gpa','procrustes'],['fine','fine']];
const CNT={doc:['documenti'],cer:['citazioni cercate'],tro:['ritrovate alla lettera'],ril:['rilievi'],cri:['critici · anomalie'],fon:['fonti interrogate'],ev:['eventi']};
let C={},ES=null,TS=[],T0=0,FIL=new Set(['documento','testo','cerca','rilievo','esito','fonte','consultazione','controprova','controprova_doc','controprova_fine','avvio','fine','errata','media','conto','requisito','scheletro_doc','scheletro_gpa','scheletro_morfospazio','scheletro_allineamento','scheletro_filogenesi','assenza','esterna']);
$('#fasi').innerHTML=FASI.map(f=>`<i title="${f[1]}" data-f="${f[0]}"></i>`).join('');
$('#cfil').innerHTML=[['cerca','citazioni'],['rilievo','rilievi'],['fonte','fonti'],['controprova','controprova']].map(([k,t])=>`<label><input type="checkbox" checked data-k="${k}">${t}</label>`).join('');
$('#cfil').onchange=e=>{const k=e.target.dataset.k;const on=e.target.checked;(k==='controprova'?['controprova','controprova_doc','controprova_fine']:k==='fonte'?['fonte','consultazione','esterna']:k==='rilievo'?['rilievo','esito','assenza']:[k]).forEach(x=>on?FIL.add(x):FIL.delete(x))};
function contatori(){$('#cnt').innerHTML=Object.entries(CNT).map(([k,[t]])=>`<div><b id="c-${k}">${C[k]||0}</b><span>${t}</span></div>`).join('')}
function incr(k,n=1){C[k]=(C[k]||0)+n;const b=$('#c-'+k);if(b){b.textContent=C[k];b.classList.add('vivo');clearTimeout(b._t);b._t=setTimeout(()=>b.classList.remove('vivo'),400)}}
function fase(t){const i=FASI.findIndex(f=>f[0]===t||(t==='testo'&&f[0]==='documento')||(t==='esito'&&f[0]==='rilievo')||(t==='consultazione'&&f[0]==='fonte')||(t.startsWith('scheletro')&&f[0]==='scheletro_gpa'));
 if(i>=0)document.querySelectorAll('#fasi i').forEach((x,j)=>{if(j<=i&&(j===i||x.classList.contains('on')||j<3))x.classList.add('on')})}
function riga(e){let k=e.tipo,cls='k-'+k,m='';
 switch(k){case 'avvio':m=`${e.caso||''} · ${e.modalita||''} · livello ${e.livello||''}`;break;
  case 'documento':m=`${e.id} · ${e.ruolo||''} · ${e.file||''}`;incr('doc');break;case 'testo':m=`${e.id} · ${e.pagine} pagine`;break;
  case 'cerca':m=`[${e.rif}] ${e.doc} p.${e.pagina??'—'} «${(e.testo||'').slice(0,90)}»`;incr('cer');if(e.trovata)incr('tro');else cls+=' no';break;
  case 'rilievo':m=`${e.id} · ${e.gravita||''} · ${e.titolo||''}`;incr('ril');break;
  case 'esito':m=`${e.id} → ${e.verificato?'verificato':'non verificato'}${e.critico?' · CRITICO':''}`;if(e.critico){incr('cri');cls+=' crit'}break;
  case 'fonte':m=`${e.fonte} · ${e.cache?'cache':'rete'} · ${e.stato} · ${(e.url||'').slice(0,80)}`;incr('fon');break;
  case 'controprova_doc':m=`${e.doc} · file ${e.impronta_uguale?'identico a quello analizzato':'CAMBIATO dopo l\'analisi'} · seconda lettura: ${e.estrattore}`;if(/non disponibile|fallita/.test(e.estrattore||''))cls+=' no';break;
  case 'controprova':m=`[${e.rif}] ${e.genere} · ${e.esito}`;break;
  case 'scheletro_doc':m=`${e.id} · ${(e.modello||'').replace('ANAC ','')} · ${e.sezioni} sezioni · ${e.omologhi} omologhe${e.implicita&&!(e.anomalie||[]).includes('numerazione implicita')?' · numerazione implicita':''}${e.anomalie&&e.anomalie.length?' · '+e.anomalie.join(', '):''}`;incr('doc');if(e.anomalie)incr('cri',e.anomalie.length);break;
  case 'scheletro_gpa':m=`Procrustes generalizzata · ${e.documenti} documenti × ${e.punti} punti omologhi · rotazione ${e.rotazione?'sì':'no'}`;break;
  case 'scheletro_morfospazio':m=`PC1 ${((e.varianza[0]||0)*100).toFixed(1)}% · PC2 ${((e.varianza[1]||0)*100).toFixed(1)}% · forme anomale: ${(e.anomale||[]).join(', ')||'nessuna'}`;break;
  case 'scheletro_allineamento':m=`allineamento multiplo dei titoli · ${e.documenti} documenti · ${e.conservate} colonne conservate · ANAC non emerse: ${Object.entries(e.anac_non_emerse||{}).map(([a,b])=>a+' '+b.length).join(', ')}`;break;
  case 'scheletro_filogenesi':m='copie più vicine: '+(e.gemelli||[]).map(g=>g[0]+'~'+g[1]+' '+g[2]).join(' · ');break;
  case 'fine':m=`verificati ${e.verificati} · critici ${e.critici}`;break;
  default:m=Object.entries(e).filter(([a])=>!['t_us','tipo','seq','ora'].includes(a)).map(([a,b])=>a+'='+(typeof b==='object'?JSON.stringify(b):b)).join(' ').slice(0,160)}
 incr('ev');{const g=gruppo(k==='cerca'&&!e.trovata?'cerca-no':k);TS.push({t:performance.now(),g});nota(g,!!e.critico)}fase(k);if(!FIL.has(k))return;
 const L=$('#log'),d=document.createElement('div');d.innerHTML=`<span class="t">${((e.t_us||0)/1e6).toFixed(3)}s</span><span class="k ${cls}">${k}</span>${m.replace(/</g,'&lt;')}`;
 L.appendChild(d);while(L.children.length>600)L.firstChild.remove();L.scrollTop=L.scrollHeight}
const GR=[['lettura','#9ab6ff',/^(documento|testo|avvio)$/],['citazione trovata','#5ccbe0',/^cerca$/],['citazione non trovata','#ff7a70',/^cerca-no$/],['rilievo','#ffb547',/^rilievo$/],['esito','#7fdb8a',/^esito$/],['fonte esterna','#c79bff',/^(fonte|consultazione)$/],['controprova','#e8d97a',/^controprova/],['struttura','#f29ad8',/^scheletro/],['altro','#6b7f88',/./]];
const gruppo=k=>GR.findIndex(g=>g[2].test(k));
$('#leg').insertAdjacentHTML('beforeend',GR.map(g=>`<span><i style="background:${g[1]}"></i>${g[0]}</span>`).join('')+'<button id="audio" type="button" aria-pressed="false" title="Sonifica la console: una nota breve per evento (altezza secondo il tipo), un tono di fondo che segue l\'altezza delle barre">🔈 audio spento</button>');
// Sonificazione (Web Audio, spenta per impostazione): nota per evento + bordone che segue le barre
let AC=null,BOR=null,BG=null,ULT=0;const SCALA=[523,659,262,392,784,880,587,698,330];
function audioOn(){if(AC)return;AC=new (window.AudioContext||window.webkitAudioContext)();BOR=AC.createOscillator();BG=AC.createGain();const f=AC.createBiquadFilter();f.type='lowpass';f.frequency.value=600;BOR.type='sawtooth';BOR.frequency.value=55;BG.gain.value=0;BOR.connect(f).connect(BG).connect(AC.destination);BOR.start()}
function audioOff(){if(AC){AC.close();AC=BOR=BG=null}}
$('#audio').onclick=e=>{const b=e.currentTarget,on=!AC;on?audioOn():audioOff();b.classList.toggle('on',on);b.setAttribute('aria-pressed',on);b.textContent=on?'🔊 audio acceso':'🔈 audio spento'};
function nota(g,crit){if(!AC)return;const t=AC.currentTime;if(t-ULT<0.035)return;ULT=t;const o=AC.createOscillator(),v=AC.createGain();
 o.type=g===2||crit?'square':'sine';o.frequency.value=crit?110:SCALA[g]||440;v.gain.setValueAtTime(0.0001,t);v.gain.exponentialRampToValueAtTime(crit?0.12:0.07,t+0.008);v.gain.exponentialRampToValueAtTime(0.0001,t+(crit?0.35:0.12));
 o.connect(v).connect(AC.destination);o.start(t);o.stop(t+0.4)}
(function anima(){const c=$('#attivita');if(c.offsetWidth){const W=c.width=c.offsetWidth*devicePixelRatio,H=c.height=46*devicePixelRatio,x=c.getContext('2d');const now=performance.now(),B=60,span=15000;
 const h=new Array(B).fill(0),hg=Array.from({length:B},()=>new Array(GR.length).fill(0));TS=TS.filter(t=>now-t.t<span);TS.forEach(t=>{const i=Math.min(B-1,Math.floor((span-(now-t.t))/span*B));h[i]++;hg[i][t.g]++});const mx=Math.max(4,...h);
 hg.forEach((col,i)=>{let y=H;x.globalAlpha=.35+.65*i/B;col.forEach((v,g)=>{if(!v)return;const bh=v/mx*(H-4);x.fillStyle=GR[g][1];x.fillRect(i*W/B+1,y-bh,W/B-2,bh);y-=bh})});
 if(BG){const r=(h[B-1]+h[B-2]+h[B-3])/3/mx;BG.gain.setTargetAtTime(r>0?0.015+0.05*r:0,AC.currentTime,0.15);BOR.frequency.setTargetAtTime(55+165*r,AC.currentTime,0.2)}}requestAnimationFrame(anima)})();
async function apriConsole(etichetta){C={};contatori();$('#log').innerHTML='';document.querySelectorAll('#fasi i').forEach(x=>x.classList.remove('on'));$('#console').style.display='block';
 $('#cstato').textContent=etichetta;if(ES)ES.close();const n=await fetch('/flusso-pos').then(r=>r.json()).then(j=>j.prossimo).catch(()=>0);
 ES=new EventSource('/flusso?da='+n);ES.onmessage=m=>{try{riga(JSON.parse(m.data))}catch(_){}};$('#console').scrollIntoView({behavior:'smooth',block:'start'})}
function chiudiConsole(t){$('#cstato').textContent=t;const mio=ES;setTimeout(()=>{if(mio){mio.close();if(ES===mio)ES=null}},1500)}
$('#skv').onclick=async()=>{const c=$('#skc').value.trim();if(!c){$('#sks').innerHTML='<span class="err">Indica la cartella.</span>';return}
 $('#skv').disabled=true;await apriConsole('morfometria in corso…');const t0=performance.now();
 try{const r=await fetch('/scheletro',{method:'POST',body:JSON.stringify({cartella:c})});const j=await r.json();if(!r.ok)throw new Error(j.errore);
  $('#sks').innerHTML=`${j.documenti} disciplinari · ${j.anomalie} anomalie di struttura · <a href="${j.pagina}" target="_blank">apri il morfospazio</a>`;chiudiConsole(`fatto in ${((performance.now()-t0)/1000).toFixed(1)} s`);window.open(j.pagina)}
 catch(e){$('#sks').innerHTML='<span class="err">'+e.message+'</span>';chiudiConsole('errore')}finally{$('#skv').disabled=false}};
$('#vai').onclick=async()=>{if($('#vai').disabled)return;const caso=$('#caso').value.trim();if(!files.length&&!caso){$('#stato').innerHTML='<span class="err">Scegli almeno il documento principale.</span>';return}
 if(files.length&&!files.some(f=>f.ruolo==='principale')){$('#stato').innerHTML='<span class="err">Manca il documento principale.</span>';return}
 const fd=new FormData();files.filter(f=>!f.pre).forEach(f=>fd.append('file',f.file,f.file.name));
 const cfg={caso,precaricato:!!PRE,documenti:files.map(f=>({id:f.id,nome:f.file.name,ruolo:f.ruolo,versione_di:f.di,pre:!!f.pre})),livello:$('#liv').value,
  soglia:$('#sogv').textContent==='predefinita'?null:+$('#sog').value,ancore:$('#anc').checked,offline:document.querySelector('[name=rete]:checked').value==='offline',
  email:$('#mail').value,rilevatori:[...document.querySelectorAll('#ril input:checked')].map(x=>x.value),requisiti:$('#req').value};
 fd.append('config',JSON.stringify(cfg));$('#vai').disabled=true;await apriConsole('analisi in corso…');$('#stato').textContent='Analisi in corso: lettura, verifica delle citazioni, controlli esterni…';const t0=performance.now();
 try{const r=await fetch('/analizza',{method:'POST',body:fd});const j=await r.json();if(!r.ok)throw new Error(j.errore||r.status);
  const R=j.riepilogo;$('#kpi').innerHTML=[[R.critici,'vincoli critici nel principale'],[R.critici_altri_documenti,'critici negli altri documenti'],[R.verificati+'/'+R.rilievi,'rilievi verificati'],[R.osservazioni,'osservazioni di terzi riscontrate'],[(R.fonti.conforme||0)+' · '+(R.fonti.difforme||0)+' · '+(R.fonti['non consultata']||0),'fonti: conformi · difformi · non consultate']].map(([v,t])=>`<div><b>${v}</b><span>${t}</span></div>`).join('');
  $('#apriR').onclick=()=>window.open(j.report);$('#apriG').onclick=()=>window.open(j.regia);$('#apriC').style.display=j.principale?'':'none';$('#apriS').style.display=j.principale?'':'none';CARTELLA=j.cartella;
  $('#apriS').onclick=async()=>{const m=await fetch('/modelli').then(r=>r.json());$('#modsch').innerHTML=m.modelli.map(x=>`<option value="${x.id}">${x.nome} · ${x.sezioni} sezioni${x.origine==='utente'?' · tuo':''}</option>`).join('');$('#schbox').style.display='block'};$('#apriC').onclick=()=>window.open('/corpus?documento='+encodeURIComponent(j.principale));$('#dove').innerHTML='Cartella di lavoro: <code>'+j.cartella+'</code>';$('#esito').style.display='block';
  $('#stato').textContent=`Fatto in ${((performance.now()-t0)/1000).toFixed(1)} s.`;chiudiConsole(`fatto in ${((performance.now()-t0)/1000).toFixed(1)} s`)}
 catch(e){$('#stato').innerHTML='<span class="err">Errore: '+e.message+'</span>';chiudiConsole('errore')}finally{$('#vai').disabled=false}};
</script></body></html>"""


def _sicuro(nome: str) -> str:
    nome = Path(nome).name
    return re.sub(r"[^\w.\-]+", "_", nome)[:120] or "file"


def _requisiti(testo: str, principale: str) -> list[dict]:
    out = []
    for riga in (testo or "").splitlines():
        parti = [p.strip() for p in riga.split("|")]
        if len(parti) < 3 or not parti[0]:
            continue
        facolt = len(parti) > 3 and parti[3].lower().startswith("facolt")
        out.append({"id": parti[0], "titolo": parti[1], "cerca": [x.strip() for x in parti[2].split(";") if x.strip()],
                    "documenti": [principale], "obbligatorio": not facolt})
    return out


def prepara_caso(base: Path, cfg: dict, file: dict[str, bytes]) -> Path:
    """Scrive la cartella di lavoro (doc/ + caso.json) a partire dai file caricati e dalla configurazione.

    La cache delle fonti esterne è condivisa tra le analisi (base/cache_fonti): una risposta già registrata
    con la sua data non si richiede di nuovo."""
    cart = base / f"analisi-{datetime.now():%Y%m%d-%H%M%S}"
    (cart / "doc").mkdir(parents=True, exist_ok=True)
    documenti = {}
    for d in cfg["documenti"]:
        nome = _sicuro(d["nome"])
        if not (nome.lower().endswith(FORMATI) or nome.lower() in NOMI_CODICE):
            raise ValueError(f"formato non supportato: {nome}")
        (cart / "doc" / nome).write_bytes(file[d["nome"]])
        documenti[d["id"]] = {"titolo": Path(d["nome"]).stem, "file": f"doc/{nome}", "ruolo": d["ruolo"]}
        if d["ruolo"] == "versione_precedente" and d.get("versione_di"):
            documenti[d["id"]]["versione_di"] = d["versione_di"]
    principale = next(k for k, v in documenti.items() if v["ruolo"] == "principale")
    caso = {"titolo": f"Analisi di {documenti[principale]['titolo']}",
            "modalita": "singolo" if len(documenti) == 1 else "multiplo", "documenti": documenti,
            "rilevatori": cfg.get("rilevatori", []), "requisiti": _requisiti(cfg.get("requisiti", ""), principale),
            "fonti": {"cache": "../cache_fonti", "offline": bool(cfg.get("offline")), "email": cfg.get("email", "")},
            "parametri": {"ambito": {"importi": ["principale", "allegato"],
                                     "citazioni": ["principale", "allegato", "versione_precedente"],
                                     "samuelson": ["principale", "allegato", "versione_precedente"]}}}
    (cart / "caso.json").write_text(json.dumps(caso, ensure_ascii=False, indent=1), encoding="utf-8")
    return cart


def _req_testo(reqs: list[dict]) -> str:
    righe = []
    for q in reqs:
        righe.append(" | ".join([q["id"], q["titolo"], "; ".join(q["cerca"])] + ([] if q.get("obbligatorio", True) else ["facoltativo"])))
    return "\n".join(righe)


def descrivi_caso(cart: Path) -> dict:
    from .modello import Caso
    c = Caso.carica(cart)
    docs = []
    for k, m in c.documenti.items():
        p = c.percorso_doc(k)
        docs.append({"id": k, "nome": p.name, "titolo": m.get("titolo", k), "ruolo": m.get("ruolo", "principale"),
                     "versione_di": m.get("versione_di", ""), "bytes": p.stat().st_size if p.exists() else 0,
                     "manca": not p.exists()})
    return {"titolo": c.titolo, "cartella": str(c.cartella), "documenti": docs, "requisiti": _req_testo(c.requisiti),
            "rilevatori": c.rilevatori, "offline": bool((c.fonti or {}).get("offline")), "n_rilievi": len(c.rilievi),
            "n_errata": len(c.errata), "n_medie": len(c.medie)}


def _applica(caso, cfg: dict, file: dict[str, bytes], cart: Path):
    """Ruoli cambiati, documenti tolti o aggiunti dalla pagina, sopra un caso precaricato (in memoria)."""
    nuovi = {}
    for d in cfg.get("documenti", []):
        if d.get("pre") and d["id"] in caso.documenti:
            m = dict(caso.documenti[d["id"]], ruolo=d["ruolo"])
            if d["ruolo"] == "versione_precedente" and d.get("versione_di"):
                m["versione_di"] = d["versione_di"]
            nuovi[d["id"]] = m
        elif not d.get("pre"):
            nome = _sicuro(d["nome"])
            if not (nome.lower().endswith(FORMATI) or nome.lower() in NOMI_CODICE):
                raise ValueError(f"formato non supportato: {nome}")
            (cart / "aggiunti").mkdir(exist_ok=True)
            (cart / "aggiunti" / nome).write_bytes(file[d["nome"]])
            nuovi[d["id"]] = {"titolo": Path(d["nome"]).stem, "file": f"aggiunti/{nome}", "ruolo": d["ruolo"]}
            if d.get("versione_di"):
                nuovi[d["id"]]["versione_di"] = d["versione_di"]
    tolti = set(caso.documenti) - set(nuovi)
    caso.documenti = nuovi
    # i rilievi impostati che citano documenti tolti non si possono più verificare: si escludono
    usa = lambda x: not ({c["doc"] for c in x.get("citazioni", [])} | {a["doc"] for a in x.get("assenze", [])}) & tolti
    caso.rilievi = [x for x in caso.rilievi if usa(x)]
    caso.errata = [x for x in caso.errata if x["doc"] not in tolti]
    caso.medie = [x for x in caso.medie if not ({x["complessiva"]["doc"]} | {p["doc"] for p in x["parti"]}) & tolti]
    caso.conti = [x for x in caso.conti if not ({v["doc"] for v in x["voci"]} | {x["dichiarato"]["doc"]}) & tolti]
    if cfg.get("requisiti") is not None:
        principale = next((k for k, v in nuovi.items() if v["ruolo"] == "principale"), None)
        caso.requisiti = _requisiti(cfg["requisiti"], principale) if principale else []
    return caso


class _Gestore(BaseHTTPRequestHandler):
    base: Path = Path("casi_privati")
    caso: Path | None = None
    server_version = f"BISSO/{__version__}"

    def log_message(self, fmt, *args):      # niente rumore in console
        pass

    def _json(self, codice: int, dati: dict):
        b = json.dumps(dati, ensure_ascii=False).encode()
        self.send_response(codice)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            b = (PAGINA.replace("__VER__", __version__)
                 .replace("__RIL__", json.dumps(DESCRIZIONI, ensure_ascii=False))
                 .replace("__RUOLI__", json.dumps(RUOLI, ensure_ascii=False))
                 .replace("__ACCEPT__", ",".join(FORMATI))).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if self.path == "/flusso-pos":
            return self._json(200, {"prossimo": BUS.prossimo})
        if self.path.startswith("/flusso"):
            return self._flusso()
        if self.path.startswith("/morfospazio/"):
            f = (self.base / "_scheletro" / self.path.split("/", 2)[2]).resolve()
            if (self.base / "_scheletro").resolve() in f.parents and f.exists():
                b = f.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
            return self.send_error(404)
        if self.path.split("?")[0] == "/caso":
            from urllib.parse import parse_qs, urlparse
            q = parse_qs(urlparse(self.path).query)
            cart = Path(q["caso"][0]).expanduser() if q.get("caso") else self.caso
            try:
                return self._json(200, descrivi_caso(cart) if cart else {})
            except Exception as e:
                return self._json(200, {"errore": str(e)})
        m = re.fullmatch(r"/esiti/([\w\-]+)/(report|regia)\.html", self.path)
        if m:
            f = (self.base / m.group(1) / "esiti" / f"{m.group(2)}.html").resolve()
            if self.base.resolve() in f.parents and f.exists():
                b = f.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mimetypes.types_map[".html"] + "; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
        self.send_error(404)

    def _flusso(self):
        """Server-Sent Events: la console riceve gli eventi della traccia mentre l'analisi procede."""
        m = re.search(r"da=(\d+)", self.path)
        n = int(m.group(1)) if m else BUS.prossimo
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        fine = time.time() + 1800
        try:
            while time.time() < fine:
                nuovi = BUS.dopo(n)
                if not nuovi:
                    self.wfile.write(b": battito\n\n")
                for e in nuovi:
                    self.wfile.write(f"id: {e['seq']}\ndata: {json.dumps(_sintesi(e), ensure_ascii=False, default=str)}\n\n".encode())
                    n = e["seq"] + 1
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _scheletro(self, cfg: dict):
        from . import scheletro, trace
        from .morfospazio import pagina
        cart = Path(cfg.get("cartella", "")).expanduser().resolve()
        if not cart.is_dir():
            return self._json(400, {"errore": f"cartella inesistente: {cart}"})
        trace.evento("avvio", caso=f"scheletro · {cart.name}", modalita="scheletro", livello="—", soglia=None)
        testi = scheletro.carica_cartella(cart, cfg.get("filtro") or r"disc|discipl|let|invito|all1|all\b|dis\b")
        if not testi:
            return self._json(400, {"errore": "nessun disciplinare riconosciuto nella cartella"})
        ris = scheletro.analizza(testi)
        out = self.base / "_scheletro"
        out.mkdir(parents=True, exist_ok=True)
        nome = re.sub(r"[^\w\-]+", "_", cart.name) + ".html"
        (out / nome).write_text(pagina(ris, cart.name), encoding="utf-8")
        n_an = sum(1 for d in ris["documenti"].values() for x in d.get("anomalie", []) if x["tipo"] != "sezione senza omologo")
        trace.evento("fine", verificati=len(testi), critici=n_an, critici_altrove=0, respinti=0)
        return self._json(200, {"documenti": len(testi), "anomalie": n_an, "pagina": f"/morfospazio/{nome}",
                                "varianza": ris.get("pca", {}).get("varianza", [])[:2]})

    def do_POST(self):
        if self.path == "/scheletro":
            n = int(self.headers.get("Content-Length", 0))
            try:
                return self._scheletro(json.loads(self.rfile.read(n) or b"{}"))
            except Exception as e:
                return self._json(400, {"errore": f"{type(e).__name__}: {e}"})
        if self.path != "/analizza":
            return self.send_error(404)
        n = int(self.headers.get("Content-Length", 0))
        if n > MAX_BYTES:
            return self._json(413, {"errore": "file troppo grandi"})
        corpo = self.rfile.read(n)
        msg = BytesParser(policy=HTTP).parsebytes(
            b"Content-Type: " + self.headers["Content-Type"].encode() + b"\r\n\r\n" + corpo)
        file, cfg = {}, {}
        for parte in msg.iter_parts():
            nome = parte.get_param("name", header="content-disposition")
            if nome == "config":
                cfg = json.loads(parte.get_payload(decode=True).decode("utf-8"))
            elif nome == "file":
                file[parte.get_filename()] = parte.get_payload(decode=True)
        try:
            from .analisi import analizza
            from .modello import Caso
            from .verifica import Impostazioni
            if cfg.get("precaricato") and cfg.get("caso"):
                cart = Path(cfg["caso"]).expanduser().resolve()
                caso = _applica(Caso.carica(cart), cfg, file, cart)
                nomi = cfg.get("rilevatori")
            elif cfg.get("caso") and not cfg.get("documenti"):
                cart = Path(cfg["caso"]).expanduser().resolve()
                if cart.is_file():
                    cart = cart.parent
                caso = Caso.carica(cart)
                nomi = cfg.get("rilevatori") or None
            else:
                cart = prepara_caso(self.base, cfg, file)
                caso = Caso.carica(cart)
                nomi = None
            imp = Impostazioni(cfg.get("livello", "normalizzato"), cfg.get("soglia"), cfg.get("ancore", True))
            t0 = time.perf_counter()
            ris = analizza(caso, imp, rilevatori=nomi, offline=bool(cfg.get("offline")), email=cfg.get("email", ""))
            ris.salva(cart / "esiti")
            # i casi fuori dalla cartella di lavoro si aprono comunque: li si collega sotto base con un nome stabile
            cart = cart.resolve()
            chiave = cart.name if self.base.resolve() in cart.parents else None
            if chiave is None:
                link = self.base / f"esterno-{cart.name}"
                link.mkdir(parents=True, exist_ok=True)
                (link / "esiti").mkdir(exist_ok=True)
                for x in ("report.html", "regia.html"):
                    (link / "esiti" / x).write_bytes((cart / "esiti" / x).read_bytes())
                chiave = link.name
            self._json(200, {"riepilogo": ris.riepilogo(), "secondi": round(time.perf_counter() - t0, 1),
                             "report": f"/esiti/{chiave}/report.html", "regia": f"/esiti/{chiave}/regia.html",
                             "cartella": str(cart),
                             "principale": next((str(caso.percorso_doc(k).resolve()) for k in caso.documenti
                                                 if caso.ruolo(k) == "principale"), None)})
        except Exception as e:                # l'errore va mostrato all'utente, non nascosto
            self._json(400, {"errore": f"{type(e).__name__}: {e}"})


def caso_da_percorso(base: Path, percorso: Path) -> Path:
    """Un fascicolo pronto da un file o da una cartella senza caso.json: i documenti restano dove sono.

    Il principale è il file che lo dichiara nel nome (relazione, disciplinare, principale, capitolato…) o, in
    mancanza, il più grande; gli altri sono allegati. I ruoli si correggono poi nella tabella del fascicolo."""
    percorso = Path(percorso).expanduser().resolve()
    if percorso.is_dir() and (percorso / "caso.json").exists():
        return percorso
    file = [percorso] if percorso.is_file() else sorted(
        p for p in percorso.iterdir() if p.is_file() and (p.suffix.lower() in FORMATI or p.name.lower() in NOMI_CODICE))
    if not file:
        raise ValueError(f"nessun documento leggibile in {percorso}")
    nomi = re.compile(r"relazion|disciplin|principal|capitolat|bando|contratt|piano|progett|determin|delibera", re.I)
    princ = next((p for p in file if nomi.search(p.stem)), max(file, key=lambda p: p.stat().st_size))
    documenti = {}
    for p in file:
        k = re.sub(r"[^a-z0-9]+", "_", p.stem.lower()).strip("_")[:28] or "doc"
        while k in documenti:
            k += "_"
        documenti[k] = {"titolo": p.stem, "file": str(p), "ruolo": "principale" if p == princ else "allegato"}
    cart = base / f"fascicolo-{datetime.now():%Y%m%d-%H%M%S}"
    cart.mkdir(parents=True, exist_ok=True)
    caso = {"titolo": f"Fascicolo di {princ.stem}", "modalita": "singolo" if len(file) == 1 else "multiplo",
            "documenti": documenti, "rilevatori": list(DESCRIZIONI), "requisiti": [],
            "fonti": {"cache": "../cache_fonti", "offline": True, "email": ""}}
    (cart / "caso.json").write_text(json.dumps(caso, ensure_ascii=False, indent=1), encoding="utf-8")
    return cart


def avvia(cartella: str = "casi_privati", porta: int = 8765, apri: bool = True, caso: str | None = None):
    """L'interfaccia dei fascicoli dentro l'applicazione unica (stesso server del laboratorio)."""
    from .app import avvia as avvia_app
    avvia_app(porta=porta, apri=apri, cartella=cartella, caso=caso, inizio="/fascicolo")
