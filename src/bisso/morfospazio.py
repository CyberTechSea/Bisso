"""Pagina del morfospazio: scheletri allineati alla filogenesi, PCA, griglia TPS, anomalie di struttura.

Tutto è disegnato in SVG dal JSON di `scheletro.analizza`, dentro un unico file HTML senza dipendenze.
"""
from __future__ import annotations

import html
import json
from datetime import datetime

from . import __version__

_PAGINA = r"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BISSO · morfometria dello scheletro</title>
<style>
:root{--bg:#0a0f13;--pan:#10181e;--line:#1f2c34;--ink:#d9e4e8;--mute:#7d929c;--acc:#4fd1e0;--ko:#ff5d52;--ok:#6fdc8c;--warn:#ffb547;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 "IBM Plex Sans",system-ui,sans-serif}
header{padding:20px 26px;border-bottom:1px solid var(--line);display:flex;flex-wrap:wrap;gap:18px;align-items:flex-end;justify-content:space-between}
h1{margin:0;font-size:20px}h1 b{color:var(--acc)}.sub{color:var(--mute);font:12px var(--mono);margin-top:4px}
a{color:var(--acc)}#indietro{font:12px var(--mono);text-decoration:none;display:none}
.kpi{display:flex;flex-wrap:wrap;gap:8px}.kpi div{border:1px solid var(--line);border-radius:8px;padding:7px 11px;background:var(--pan)}
.kpi b{display:block;font:600 20px/1.1 var(--mono)}.kpi span{font-size:11.5px;color:var(--mute)}
main{padding:14px 26px 40px;display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:14px}
.pan{background:var(--pan);border:1px solid var(--line);border-radius:10px;padding:12px 14px}.pan.wide{grid-column:1/-1}
h2{font:600 11.5px/1 var(--mono);letter-spacing:.09em;text-transform:uppercase;color:var(--mute);margin:2px 0 10px;display:flex;justify-content:space-between;gap:10px}
h2 span{color:var(--acc);text-transform:none;letter-spacing:0}
.nota{color:var(--mute);font-size:12.5px;margin:6px 0 0}svg{display:block;width:100%;height:auto}
svg text{font-family:var(--mono);fill:var(--mute)}.riga:hover rect.sfondo{fill:#16232b}.sel rect.sfondo{fill:#173039}
table{width:100%;border-collapse:collapse;font-size:12.5px}td,th{padding:5px 6px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{color:var(--mute);font:600 11px var(--mono)}
.t-salto,.t-ripetuto{color:var(--ko)}.t-implicita{color:var(--warn)}.t-inversione{color:var(--acc)}.t-novita{color:var(--mute)}
.leg{display:flex;flex-wrap:wrap;gap:4px 10px;font:11px var(--mono);color:var(--mute);margin-top:8px}.leg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
#tip{position:fixed;pointer-events:none;background:#0d1519;border:1px solid var(--acc);border-radius:6px;padding:6px 8px;font:12px var(--mono);max-width:360px;display:none;z-index:9}
@media(max-width:900px){main{grid-template-columns:1fr}}
</style></head><body>
<header><div><a id="indietro" href="#">← vetrina</a><h1><b>BISSO</b> · morfometria dello scheletro</h1>
<div class="sub">__TITOLO__ · modelli di riferimento: bando tipo ANAC n. 1/2017 e n. 1/2021 (il più adatto a ciascun documento) · BISSO __VER__ · __DATA__</div></div><div class="kpi" id="kpi"></div></header>
<main>
<div class="pan wide"><h2>Scheletri e filogenesi delle copie <span id="selnome"></span></h2>
<svg id="albero"></svg><div class="leg" id="leg"></div>
<p class="nota">A sinistra l'albero UPGMA costruito sulle frasi rare condivise (8 parole, presenti in pochi documenti): rami corti = copie dello stesso antenato. A destra ogni disciplinare come sequenza delle sue sezioni lungo il testo (0–100%): il colore è la sezione omologa del modello ANAC, il grigio una sezione propria, il segno rosso un'anomalia di numerazione. Clic su una riga per vederne la deformazione.</p></div>
<div class="pan"><h2>Morfospazio <span id="pcv"></span></h2><svg id="pca"></svg>
<p class="nota" id="allo"></p></div>
<div class="pan"><h2>Deformazione dal consenso (TPS) <span id="en"></span></h2><svg id="tps"></svg>
<p class="nota">Ascissa: centro della sezione nel testo; ordinata: estensione in scala log2 pesata 0,25 (0 = quota uguale, su = più lunga), dopo l'allineamento di Procrustes. Il punto vuoto è la sezione nel consenso, quello pieno nel documento; la griglia mostra dove il testo si allunga o si contrae. Le sezioni omesse sono stimate dal consenso e segnate con un anello tratteggiato.</p></div>
<div class="pan wide"><h2>Modello emerso dal corpus <span id="emv"></span></h2><table id="emerso"></table>
<p class="nota">Senza modello esterno: le sequenze di titoli sono allineate fra loro come sequenze biologiche (Needleman–Wunsch a stella, somiglianza delle parole del titolo). Le colonne presenti in almeno metà dei documenti sono i punti omologhi emersi; accanto, la sezione ANAC che prevale fra i titoli della colonna e la quota di titoli che le corrisponde.</p></div>
<div class="pan wide"><h2>Anomalie di struttura <span id="nan"></span></h2><table id="anom"></table></div>
</main><div id="tip"></div>
<script>
const R=__DATI__;const $=s=>document.querySelector(s);const NS='http://www.w3.org/2000/svg';
const el=(t,a={},p)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e};
if(/index|vetrina/.test(document.referrer)){const b=$('#indietro');b.style.display='inline';b.href=document.referrer}
const KEYS=R.modello.map(m=>m.chiave),TIT=Object.fromEntries(R.modello.map(m=>[m.chiave,m.titolo]));
const col=k=>{const i=KEYS.indexOf(k);return i<0?'#3a4a52':`hsl(${(i*137.5)%360} 62% ${52+(i%3)*8}%)`};
const fam=id=>id.split('_')[0];const FAM=[...new Set(Object.keys(R.documenti).map(fam))];
const fcol=id=>`hsl(${(FAM.indexOf(fam(id))*67+190)%360} 70% 62%)`;
const tip=$('#tip');const mostra=(e,t)=>{tip.innerHTML=t;tip.style.display='block';tip.style.left=Math.min(e.clientX+12,innerWidth-370)+'px';tip.style.top=(e.clientY+12)+'px'};const nascondi=()=>tip.style.display='none';
const docs=R.documenti,ids=R.filogenesi.disegno.foglie.length?R.filogenesi.disegno.foglie:Object.keys(docs);
const nAn=ids.reduce((s,k)=>s+(docs[k].anomalie||[]).filter(a=>a.tipo!=='sezione senza omologo').length,0);
$('#kpi').innerHTML=[[ids.length,'disciplinari'],[(R.usati||[]).length,'punti omologhi'],[R.pca?Math.round((R.pca.varianza[0]+R.pca.varianza[1])*100)+'%':'—','varianza PC1+PC2'],[R.allometria?R.allometria.r2_pc1.toFixed(2):'—','allometria R² (PC1)'],[nAn,'anomalie di struttura']].map(([v,t])=>`<div><b>${v}</b><span>${t}</span></div>`).join('');
let SEL=null;
// ---------- albero + scheletri
(function(){const s=$('#albero'),H=22,top=8,W=1100,DW=210,LW=230,X0=DW+LW+10,SW=W-X0-52,n=ids.length;s.setAttribute('viewBox',`0 0 ${W} ${top*2+n*H+18}`);
 const D=R.filogenesi.disegno;const maxd=Math.max(1e-9,...D.dcoord.flat());const yl=i=>top+i*H+H/2;
 D.icoord.forEach((ic,j)=>{const dc=D.dcoord[j];const pts=ic.map((x,q)=>[DW-8-dc[q]/maxd*(DW-16),yl((x-5)/10)]);
  el('path',{d:`M${pts[0][0]},${pts[0][1]}H${pts[1][0]}V${pts[2][1]}H${pts[3][0]}`,fill:'none',stroke:'#4a5d66','stroke-width':1.2},s)});
 for(let t=0;t<=10;t+=2){el('text',{x:X0+SW*t/10,y:top+n*H+14,'font-size':10,'text-anchor':'middle'},s).textContent=t*10+'%'}
 ids.forEach((k,i)=>{const d=docs[k],g=el('g',{class:'riga','data-id':k},s);g.style.cursor='pointer';
  el('rect',{class:'sfondo',x:DW,y:top+i*H,width:W-DW,height:H,fill:'transparent'},g);
  const t=el('text',{x:DW+4,y:yl(i)+4,'font-size':11.5},g);t.textContent=k.replace(/_disc.*|_disciplinare|_discipl/,'').slice(0,26);t.style.fill=fcol(k);
  if(d.modello&&d.distanza!=null){const mt=el('text',{x:DW+LW-6,y:yl(i)+4,'font-size':9.5,'text-anchor':'end'},g);mt.textContent=d.modello.replace('ANAC 1/','')}
  (d.sezioni||[]).forEach(z=>{const r=el('rect',{x:X0+z.inizio*SW,y:yl(i)-7,width:Math.max(1,(z.fine-z.inizio)*SW-1),height:14,rx:2,fill:z.omologo?col(z.omologo):'#2c3a41',stroke:z.omologo?'none':'#5d6f78','stroke-dasharray':z.omologo?'':'2 2'},g);
   r.onmousemove=e=>mostra(e,`<b>${k}</b><br>${z.numero}. ${z.titolo}<br>${z.omologo?'omologo: '+TIT[z.omologo]:'<i>sezione propria</i>'}<br>modello: ${d.modello||'—'}<br>${(z.inizio*100).toFixed(1)}–${(z.fine*100).toFixed(1)}% del testo`);r.onmouseleave=nascondi});
  (d.anomalie||[]).filter(a=>/salto|ripetuto|implicita/.test(a.tipo)).forEach(a=>{const z=(d.sezioni||[]).find(z=>a.tipo==='numero ripetuto'?z.numero===a.numero:a.prima&&a.prima.startsWith(z.numero+'.'));
   const x=z?X0+z.inizio*SW:X0-8;const m=el('path',{d:z?`M${x},${yl(i)-8}l4,-6h-8z`:`M${x},${yl(i)}l-7,-5v10z`,fill:a.tipo.includes('implicita')?'var(--warn)':'var(--ko)'},g);m.onmousemove=e=>mostra(e,`<b>${a.tipo}</b><br>${a.spiegazione}`);m.onmouseleave=nascondi});
  if(d.distanza!=null){const tt=el('text',{x:W-6,y:yl(i)+4,'font-size':10,'text-anchor':'end'},g);tt.textContent=d.distanza.toFixed(3)}
  if(d.distanza==null){const ex=el('text',{x:W-6,y:yl(i)+4,'font-size':10,'text-anchor':'end'},g);ex.textContent='non allineato'}
  g.onclick=()=>scegli(k)})})();
$('#leg').innerHTML=(R.usati||KEYS).map(k=>`<span><i style="background:${col(k)}"></i>${TIT[k]}</span>`).join('')+'<span><i style="background:#2c3a41;outline:1px dashed #5d6f78"></i>sezione propria</span>';
// ---------- PCA
(function(){const s=$('#pca');if(!R.pca){s.outerHTML='<p class="nota">Servono almeno tre documenti con sei sezioni riconosciute.</p>';return}
 const P=ids.filter(k=>docs[k].punteggi).map(k=>[k,docs[k].punteggi[0],docs[k].punteggi[1]]);const W=460,H=340,m=34;s.setAttribute('viewBox',`0 0 ${W} ${H}`);
 const xs=P.map(p=>p[1]),ys=P.map(p=>p[2]);const ex=(a)=>{const lo=Math.min(...a),hi=Math.max(...a),p=(hi-lo)*.12||.01;return[lo-p,hi+p]};const [x0,x1]=ex(xs),[y0,y1]=ex(ys);
 const X=v=>m+(v-x0)/(x1-x0)*(W-2*m),Y=v=>H-m-(v-y0)/(y1-y0)*(H-2*m);
 el('line',{x1:X(0),x2:X(0),y1:m-10,y2:H-m,stroke:'#22323a'},s);el('line',{x1:m,x2:W-m,y1:Y(0),y2:Y(0),stroke:'#22323a'},s);
 el('text',{x:W-m,y:H-10,'font-size':11,'text-anchor':'end'},s).textContent=`PC1 · ${(R.pca.varianza[0]*100).toFixed(1)}%`;
 const ty=el('text',{x:12,y:m-14,'font-size':11},s);ty.textContent=`PC2 · ${(R.pca.varianza[1]*100).toFixed(1)}%`;
 $('#pcv').textContent=`PC1 ${(R.pca.varianza[0]*100).toFixed(0)}% · PC2 ${(R.pca.varianza[1]*100).toFixed(0)}%`;
 P.forEach(([k,a,b])=>{const c=el('circle',{cx:X(a),cy:Y(b),r:docs[k].anomala?8:6,fill:fcol(k),'fill-opacity':.85,stroke:docs[k].anomala?'var(--ko)':'#0a0f13','stroke-width':2,'data-id':k},s);c.style.cursor='pointer';
  c.onmousemove=e=>mostra(e,`<b>${k}</b><br>distanza dal consenso ${docs[k].distanza.toFixed(3)}${docs[k].anomala?' · <span style="color:var(--ko)">forma anomala</span>':''}<br>${docs[k].omologhi} sezioni omologhe · ${(docs[k].caratteri/1000).toFixed(0)}k caratteri`);c.onmouseleave=nascondi;c.onclick=()=>scegli(k)});
 const A=R.allometria;$('#allo').innerHTML=`Allometria: la lunghezza del documento (log caratteri) spiega il <b>${Math.round(A.r2_pc1*100)}%</b> della PC1 e il ${Math.round(A.r2_distanza*100)}% della distanza dal consenso. Forma anomala oltre ${R.soglia_anomala.toFixed(3)} (mediana + 3·MAD). Allineamento di Procrustes ${R.rotazione?'con':'senza'} rotazione: gli assi posizione/estensione hanno un significato e non si mescolano.`})();
// ---------- TPS
function tps(k){const s=$('#tps');s.innerHTML='';const d=docs[k];if(!d.griglia){s.setAttribute('viewBox','0 0 10 1');$('#en').textContent='non allineato';return}
 const W=460,H=360,m=20;s.setAttribute('viewBox',`0 0 ${W} ${H}`);const [lo,hi]=[[Infinity,Infinity],[-Infinity,-Infinity]];
 R.consenso.concat(d.configurazione).forEach(([x,y])=>{lo[0]=Math.min(lo[0],x);lo[1]=Math.min(lo[1],y);hi[0]=Math.max(hi[0],x);hi[1]=Math.max(hi[1],y)});
 const sc=Math.min((W-2*m)/(hi[0]-lo[0]),(H-2*m)/(hi[1]-lo[1]))*.9;const cx=(lo[0]+hi[0])/2,cy=(lo[1]+hi[1])/2;const X=x=>W/2+(x-cx)*sc,Y=y=>H/2-(y-cy)*sc;
 const cp=el('clipPath',{id:'cl'},el('defs',{},s));el('rect',{x:4,y:4,width:W-8,height:H-8,rx:6},cp);const gg=el('g',{'clip-path':'url(#cl)'},s);
 d.griglia.forEach(L=>el('path',{d:'M'+L.map(([x,y])=>X(x).toFixed(1)+','+Y(y).toFixed(1)).join('L'),fill:'none',stroke:'#2b4a55','stroke-width':.8},gg));
 el('text',{x:W-8,y:H-8,'font-size':10,'text-anchor':'end'},s).textContent='posizione nel testo →';el('text',{x:8,y:14,'font-size':10},s).textContent='↑ estensione';
 R.usati.forEach((u,i)=>{const [a,b]=R.consenso[i],[c,e]=d.configurazione[i];const miss=d.mancanti.includes(u);
  el('line',{x1:X(a),y1:Y(b),x2:X(c),y2:Y(e),stroke:col(u),'stroke-width':1.3},s);el('circle',{cx:X(a),cy:Y(b),r:3.2,fill:'none',stroke:col(u)},s);
  const p=el('circle',{cx:X(c),cy:Y(e),r:miss?6:4.2,fill:miss?'none':col(u),stroke:miss?col(u):'#0a0f13','stroke-dasharray':miss?'2 2':''},s);
  p.onmousemove=ev=>mostra(ev,`${TIT[u]}${miss?'<br><i>omessa: posizione stimata dal consenso</i>':''}`);p.onmouseleave=nascondi});
 $('#en').textContent=`${k.replace(/_disc.*/,'')} · energia di flessione ${d.energia.toFixed(2)}`}
function scegli(k){SEL=k;document.querySelectorAll('.riga').forEach(g=>g.classList.toggle('sel',g.dataset.id===k));
 document.querySelectorAll('#pca circle').forEach(c=>c.setAttribute('stroke-width',c.dataset.id===k?4:2));$('#selnome').textContent=k;tps(k)}
// ---------- anomalie
(function(){const cls={'salto di numerazione':'t-salto','numero ripetuto':'t-ripetuto','numerazione implicita':'t-implicita',"inversione d'ordine":'t-inversione','sezione senza omologo':'t-novita'};
 const righe=[];ids.forEach(k=>{const an=docs[k].anomalie||[];an.filter(a=>a.tipo!=='sezione senza omologo').forEach(a=>righe.push([k,a]));
  const nov=an.filter(a=>a.tipo==='sezione senza omologo');if(nov.length)righe.push([k,{tipo:'sezione senza omologo',spiegazione:'Sezioni assenti dal modello, aggiunte dalla stazione appaltante:',titolo:nov.map(a=>a.numero+'. '+a.titolo).join(' · '),n:nov.length}])});
 righe.sort((x,y)=>Object.keys(cls).indexOf(x[1].tipo)-Object.keys(cls).indexOf(y[1].tipo));
 $('#nan').textContent=`${nAn} anomalie · ${righe.filter(r=>r[1].n).reduce((s,r)=>s+r[1].n,0)} sezioni proprie`;
 $('#anom').innerHTML='<tr><th>Documento</th><th>Tipo</th><th>Dettaglio</th></tr>'+righe.map(([k,a])=>`<tr><td>${k}</td><td class="${cls[a.tipo]||''}">${a.tipo}</td><td>${a.spiegazione}${a.tipo==='sezione senza omologo'?' <i>'+a.titolo+'</i>':''}</td></tr>`).join('')})();
(function(){const E=R.modello_emerso;if(!E){$('#emerso').outerHTML='<p class="nota">Servono almeno tre documenti con sei sezioni.</p>';return}
 const T=E.tutti;$('#emv').textContent=`${T.righe.length} colonne conservate su ${T.documenti} documenti · centro ${T.centro}`;
 $('#emerso').innerHTML='<tr><th>Colonna emersa</th><th>Documenti</th><th>Sezione ANAC prevalente</th><th>Purezza</th></tr>'+T.righe.map(r=>`<tr><td>${r.colonna}</td><td>${r.documenti}</td><td>${r.anac==='—'?'<span class="t-novita">nessuna (sezione propria del corpus)</span>':TIT[r.anac]||r.anac}</td><td>${Math.round(r.purezza*100)}%</td></tr>`).join('')
  +`<tr><td colspan="4" class="nota">Sezioni ANAC non emerse: ${Object.entries(T.anac_non_emerse).map(([m,l])=>m+': '+(l.map(k=>TIT[k]||k).join(', ')||'nessuna')).join(' · ')}</td></tr>`
  +Object.entries(E).filter(([k])=>k!=='tutti').map(([m,v])=>`<tr><td colspan="4" class="nota">Solo i documenti più vicini a ${m} (${v.documenti}): ${v.righe.length} colonne conservate, non emerse: ${(v.anac_non_emerse[m]||[]).map(k=>TIT[k]||k).join(', ')||'nessuna'}</td></tr>`).join('')})();
const primo=ids.find(k=>docs[k].anomala)||ids.find(k=>docs[k].griglia);if(primo)scegli(primo);
</script></body></html>"""


def pagina(ris: dict, titolo: str = "Disciplinari di gara") -> str:
    dati = json.dumps(ris, ensure_ascii=False, default=float).replace("</", "<\\/")
    return (_PAGINA.replace("__DATI__", dati).replace("__VER__", __version__)
            .replace("__TITOLO__", html.escape(titolo)).replace("__DATA__", f"{datetime.now():%d/%m/%Y %H:%M}"))
