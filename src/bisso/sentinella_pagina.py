"""La dashboard della sentinella: la stessa pagina mostra una scansione dal vivo e, salvata nel report, la rigioca.

Ogni elemento grafico corrisponde a eventi reali della traccia: un filo del fascio è una voce trovata, una barra
è un conteggio di eventi in un intervallo, un numero è un contatore. Niente è decorativo.
"""
from __future__ import annotations

import json

from . import __version__

_PAGINA = r"""<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BISSO · sentinella</title>
<style>
:root{--bg:#05090b;--pan:#081013;--line:#16262c;--txt:#cfe3e8;--mute:#6f8790;--acc:#5ccbe0;--ok:#7fdb8a;--ko:#ff7a70;--warn:#ffb547;--mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:12px/1.45 var(--mono)}
a{color:var(--acc);text-decoration:none}a:hover{text-decoration:underline}
header{display:flex;flex-wrap:wrap;align-items:center;gap:8px 18px;padding:8px 14px;border-bottom:1px solid var(--line)}
header h1{font-size:15px;margin:0;letter-spacing:.04em}header h1 b{color:var(--acc)}header .sub{color:var(--mute)}
.kpi{display:flex;flex-wrap:wrap;gap:8px 16px;margin-left:auto}.kpi div{text-align:right}.kpi b{display:block;font-size:17px;color:#fff}.kpi span{color:var(--mute);font-size:10px;text-transform:uppercase}
.kpi b.vivo{color:var(--acc)}
.wrap{padding:10px 14px;display:grid;gap:10px}
.pan{background:var(--pan);border:1px solid var(--line);border-radius:4px;padding:8px 10px;min-width:0}
.pan h2{font-size:11px;margin:0 0 6px;display:flex;justify-content:space-between;color:#e3eef0;text-transform:lowercase;letter-spacing:.03em}
.pan h2 .n{color:var(--mute);font-weight:400}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--mute);margin-right:6px}
.dot.on{background:var(--acc);box-shadow:0 0 6px var(--acc)}.dot.ok{background:var(--ok)}.dot.ko{background:var(--ko)}.dot.wa{background:var(--warn)}
#src{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}
.kv{display:grid;grid-template-columns:1fr auto;gap:0 8px;color:var(--mute)}.kv b{color:var(--txt);font-weight:500;text-align:right}
.spark{width:100%;height:30px;display:block;margin-top:6px}
#mid{display:grid;grid-template-columns:230px 1fr 300px;gap:10px;height:560px}#mid>.pan{overflow:auto}
@media (max-width:1100px){#mid{grid-template-columns:1fr}}
#fibre{width:100%;height:440px;display:block;cursor:crosshair}#guarda{max-height:none!important}
.host{margin-bottom:9px}.host .nm{display:flex;justify-content:space-between}.host .nm b{font-weight:500}
.barra{height:6px;background:#132127;border-radius:3px;overflow:hidden;margin:3px 0}.barra i{display:block;height:100%;background:var(--acc);transition:width .3s}
.host.fermo .barra i{background:var(--ko)}.host .mot{color:var(--ko);font-size:11px}
#guarda{max-height:440px;overflow:auto}.g{border-left:3px solid var(--c,var(--acc));padding:4px 7px;margin-bottom:6px;background:#0a1519;animation:entra .3s}
.g .tag{font-size:10px;text-transform:uppercase;color:var(--c,var(--acc))}.g .t{color:#e3eef0}.g .m{color:var(--mute);font-size:11px}
#cal{display:flex;gap:2px;align-items:flex-end;height:46px}#cal div{flex:1;height:100%;background:#132127;position:relative;min-width:6px}
#cal div i{position:absolute;bottom:0;left:0;right:0;background:var(--acc)}#cal div.oggi{outline:1px solid var(--warn)}
#calx{display:flex;justify-content:space-between;color:var(--mute);font-size:10px;margin-top:3px}
#bot{display:grid;grid-template-columns:1.6fr 1fr 1fr 1fr;gap:10px}@media (max-width:1100px){#bot{grid-template-columns:1fr}}
#log{height:190px;overflow:auto}#log div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;animation:entra .25s}
#log .k{display:inline-block;width:92px;font-weight:600}#log .t{color:#4f6670;display:inline-block;width:58px}
.imb .rr{display:grid;grid-template-columns:120px 1fr 36px;gap:6px;align-items:center;margin:4px 0}.imb .barra{margin:0}
.leg{display:flex;flex-wrap:wrap;gap:4px 12px;color:var(--mute);font-size:11px}.leg i{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:4px;vertical-align:-1px}
button{background:#0e1c21;color:var(--txt);border:1px solid #1d3138;border-radius:4px;padding:4px 10px;font:inherit;cursor:pointer}
button.pri{border-color:var(--acc);color:var(--acc)}button.on{border-color:var(--acc);color:var(--acc)}button:disabled{opacity:.5}
#form{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center}#form label{color:var(--mute)}#form input[type=text],#form input[type=number]{background:#0a1519;border:1px solid #1d3138;color:var(--txt);font:inherit;padding:3px 6px;border-radius:3px}
.nota{color:var(--mute);font-size:11px;margin:4px 0 0}
@keyframes entra{from{opacity:0;transform:translateX(-5px)}to{opacity:1}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
#tick{overflow:hidden;white-space:nowrap;border-bottom:1px solid var(--line);background:#060c0e;font-size:11.5px;display:none}
#tick .nastro{display:inline-block;padding:5px 0;animation:scorri var(--dur,120s) linear infinite}#tick:hover .nastro{animation-play-state:paused}
#tick a{color:var(--txt);margin-right:34px}#tick a b{color:var(--acc);font-weight:500;margin-right:6px}#tick a.rig{color:#ff4f9a}#tick a.rig b{color:#ff4f9a}#tick a.rw b{color:var(--ko)}
@keyframes scorri{from{transform:translateX(0)}to{transform:translateX(-50%)}}
#oss{display:none;grid-template-columns:1.25fr 1fr 1fr;gap:10px}@media (max-width:1100px){#oss{grid-template-columns:1fr}}
#globo{width:100%;height:330px;display:block;cursor:grab}#traf{width:100%;height:150px;display:block}
.pol{display:grid;grid-template-columns:118px 1fr minmax(64px,150px);gap:6px;align-items:center;margin:3px 0}.pol svg{width:100%;height:18px}.pol b{text-align:right;font-weight:500;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
</style></head><body>
<header><h1><b>BISSO</b> · {{t:intestazione}}</h1><span class="sub" id="sub">__MODO__</span>
<div class="kpi"><div><b id="k-voci">0</b><span>voci</span></div><div><b id="k-nuove">0</b><span>nuove</span></div><div><b id="k-pert">0</b><span>pertinenti</span></div>
<div><b id="k-rig">0</b><span>ti riguardano</span></div><div><b id="k-cat">0</b><span>catalogo</span></div><div><b id="k-cla">0</b><span>clausole</span></div>
<div><b id="k-req">0</b><span>richieste</span></div><div><b id="k-cache">—</b><span>da cache</span></div></div></header>
<div id="tick" title="Notizie dalle fonti di sicurezza: passa sopra per fermare, clic per aprire"><div class="nastro" id="nastro"></div></div>
<div class="wrap">
<div class="pan" id="pform" style="display:none"><h2><span>{{t:titolo_scansione}}</span><span class="n">{{t:sotto_scansione}}</span></h2>
<div id="form"><span id="fsrc"></span>
<label>ultimi <input type="number" id="giorni" value="7" min="1" max="60" style="width:52px"> giorni</label>
<label>parole ANAC <input type="text" id="parole" value="disciplinare" style="width:180px" title="separate da virgola"></label>
<label>disciplinari da analizzare <input type="number" id="maxd" value="10" min="0" max="50" style="width:52px"></label>
<label>inventario <input type="text" id="inv" placeholder="file con prodotti e fornitori, uno per riga" style="width:260px"></label>
<label><input type="checkbox" id="off"> solo cache</label>
<button class="pri" id="vai">{{t:pulsante_avvia}}</button><span id="stato" class="nota"></span></div>
<p class="nota">{{t:nota_scansione}}</p></div>

<div id="oss">
 <div class="pan"><h2><span>{{t:titolo_globo}}</span><span class="n" id="gnota">{{t:sotto_globo}}</span></h2><canvas id="globo" role="img" aria-label="Globo con la sede, i siti interrogati dalla sentinella e i satelliti Starlink"></canvas>
  <div class="leg"><span><i style="background:#ffb547"></i>sede</span><span><i style="background:#5ccbe0"></i>siti interrogati (sede dell'ente, non del server)</span><span><i style="background:#9ab6ff"></i>satelliti Starlink</span><span><i style="background:#ff7a70"></i>attacchi web verso l'Italia</span><button id="radar" type="button" style="margin-left:auto" aria-pressed="false" title="Clic per cambiare: radar (fruscio ed eco a ogni giro), calcolatore (raffiche di bip da elaboratore anni '70, più fitte quando la sentinella lavora), spento">📡 suono spento</button></div>
  <p class="nota" id="snota">{{t:nota_satelliti}}</p></div>
 <div class="pan"><h2><span>{{t:titolo_internet_in_italia}}</span><span class="n" id="tnota">{{t:sotto_internet_in_italia}}</span></h2><canvas id="traf"></canvas>
  <div class="leg"><span><i style="background:#5ccbe0"></i>traffico (ultime 48 ore, ogni 15 min)</span><span id="tval" style="margin-left:auto"></span></div>
  <div id="att7" class="imb" style="margin-top:6px"></div>
  <p class="nota" id="cfnota">{{t:nota_cloudflare}}</p></div>
 <div class="pan"><h2><span>{{t:titolo_polso}}</span><span class="n">{{t:sotto_polso}}</span></h2><div id="polso"><p class="nota">{{t:polso_attesa}}</p></div>
  <p class="nota">{{t:nota_polso}}</p></div>
</div>
<div id="src"></div>

<div id="mid">
 <div class="pan"><h2><span>{{t:titolo_cortesia_per_sito}}</span><span class="n">{{t:sotto_cortesia_per_sito}}</span></h2><div id="host"><p class="nota">{{t:cortesia_vuota}}</p></div>
  <p class="nota">{{t:nota_cortesia}}</p></div>
 <div class="pan"><h2><span>{{t:titolo_fascio_delle_voci}}</span><span class="n" id="fnota">{{t:sotto_fascio_delle_voci}}</span></h2>
  <canvas id="fibre" role="img" aria-label="Fascio delle voci trovate: ogni filo collega sorgente, emittente, tema e riscontro"></canvas>
  <div class="leg" id="legf"></div>
  <p class="nota">{{t:nota_fascio}}</p></div>
 <div class="pan"><h2><span>{{t:titolo_da_guardare}}</span><span class="n" id="gfiltro">{{t:sotto_da_guardare}}</span></h2><div id="guarda"><p class="nota">{{t:nota_da_guardare}}</p></div></div>
</div>

<div class="pan"><h2><span>{{t:titolo_calendario}}</span><span class="n" id="caln"></span></h2><div id="cal"></div><div id="calx"></div></div>

<div id="bot">
 <div class="pan"><h2><span>{{t:titolo_registro}}</span><span class="n" id="logn">0 eventi</span></h2><div id="log"></div></div>
 <div class="pan imb"><h2><span>{{t:titolo_imbuto}}</span><span class="n">{{t:sotto_imbuto}}</span></h2><div id="imb"></div></div>
 <div class="pan imb"><h2><span>{{t:titolo_temi}}</span><span class="n">{{t:sotto_temi}}</span></h2><div id="tem"></div></div>
 <div class="pan imb"><h2><span>{{t:titolo_requisiti_r1_r6}}</span><span class="n">{{t:sotto_requisiti_r1_r6}}</span></h2><div id="reg"></div>
  <p class="nota">{{t:nota_requisiti}}</p></div>
</div>

<div class="pan"><h2><span>{{t:titolo_attivita}}</span><span class="n">{{t:sotto_attivita}}</span></h2><canvas id="att" style="width:100%;height:40px;display:block"></canvas>
<div class="leg" id="lega"></div></div>
</div>
<script>
const EVENTI=__EVENTI__, LIVE=__LIVE__, CONF=__CONF__;
const $=s=>document.querySelector(s);
const REG={R1:'servizi < 10 anni',R2:'fatturato fuori «migliori tre»',R3:'fatturato specifico su triennio',R4:'certificazioni come requisito',R5:'beni o sedi già in gara',R6:'vincolo territoriale'};
let TEMI={},SRC={},HOST={},VOCI=[],CLA=[],NODI={},ARCHI={},PART=[],FILTRO=null,TS=[],K={voci:0,nuove:0,pert:0,rig:0,cat:0,cla:0,req:0,cache:0},GIORNI=7,LOGN=0;
const colT=t=>(TEMI[t]||{}).colore||'#6b7f88';
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function kpi(){for(const k in K){const b=$('#k-'+k);if(!b)continue;const v=k==='cache'?(K.req+K.cache?Math.round(100*K.cache/(K.req+K.cache))+'%':'—'):K[k];if(b.textContent!=String(v)){b.textContent=v;b.classList.add('vivo');clearTimeout(b._t);b._t=setTimeout(()=>b.classList.remove('vivo'),350)}}}
// ---------------- sorgenti
function cardSrc(id){const s=SRC[id];if(!s.el){s.el=document.createElement('div');s.el.className='pan';$('#src').appendChild(s.el);
 s.el.innerHTML=`<h2><span><i class="dot"></i>${esc(s.nome)}</span><span class="n">${esc(s.ambito||'')}</span></h2><div class="kv"></div><canvas class="spark"></canvas>`}
 const d=s.el.querySelector('.dot');d.className='dot '+(s.stato==='in lettura'?'on':/^ok$/.test(s.stato)?'ok':s.stato?'ko':'');
 s.el.querySelector('.kv').innerHTML=`<span>stato</span><b title="${esc(s.verificato===false?'indirizzo non ancora verificato':s.verificato||'')}">${esc(s.stato||'in coda')}</b><span>voci</span><b>${s.voci}</b><span>nuove</span><b>${s.nuove}</b><span>pertinenti</span><b>${s.pert}</b><span>richieste · cache</span><b>${s.req} · ${s.cache}</b>`}
function spark(){const now=performance.now();for(const id in SRC){const s=SRC[id];if(!s.el)continue;const c=s.el.querySelector('.spark');const W=c.width=c.offsetWidth*devicePixelRatio,H=c.height=30*devicePixelRatio,x=c.getContext('2d');
 const B=40,h=new Array(B).fill(0);s.ts=s.ts.filter(t=>now-t.t<20000);s.ts.forEach(t=>h[Math.min(B-1,Math.floor((20000-(now-t.t))/20000*B))]++);const mx=Math.max(3,...h);
 h.forEach((v,i)=>{const bh=v/mx*(H-2);x.fillStyle='#5ccbe0';x.globalAlpha=.3+.7*i/B;x.fillRect(i*W/B+1,H-bh,W/B-2,bh)})}}
// ---------------- cortesia
function disegnaHost(){const T=Object.values(HOST);if(!T.length)return;const H=T.slice().sort((a,b)=>(!!b.fermo-!!a.fermo)||(b.richieste+b.cache-a.richieste-a.cache)).slice(0,9);const resto=T.length-H.length;
 $('#host').innerHTML=(resto?`<p class="nota">${T.length} siti · i ${H.length} più interrogati o fermati</p>`:'')+H.map(h=>`<div class="host${h.fermo?' fermo':''}"><div class="nm"><b>${esc(h.nome)}</b><span>${h.richieste}/${h.massimo}</span></div>
 <div class="barra"><i style="width:${Math.min(100,100*h.richieste/Math.max(1,h.massimo))}%"></i></div><div class="kv"><span>da cache</span><b>${h.cache}</b><span>attesa</span><b>${(h.attesa/1000).toFixed(1)} s</b><span>ultimo stato</span><b>${esc(h.ultimo)}</b></div>${h.fermo?`<div class="mot">fermo: ${esc(h.fermo)}</div>`:''}</div>`).join('')}
// ---------------- fascio
function nodo(col,id,et){const k=col+'|'+id;if(!NODI[k])NODI[k]={k,col,id,et:et||id,w:0};return NODI[k]}
function arco(a,b,col,voce){const k=a.k+'>'+b.k+'>'+col;if(!ARCHI[k])ARCHI[k]={a,b,col,w:0,voci:[]};const e=ARCHI[k];e.w++;e.voci.push(voce);a.w+=0;return e}
function percorso(v){const emi=v.emittente||'—';const temi=v.temi.length?v.temi:['_'];const dest=[];(v.inventario||[]).forEach(x=>dest.push(['inv:'+x,'⚑ '+x]));(v.catalogo||[]).forEach(c=>dest.push(['cat:'+c.chiave,c.chiave]));
 if(!dest.length)dest.push(['nulla','nessun riscontro']);const s=nodo(0,v.sorgente,(SRC[v.sorgente]||{}).nome||v.sorgente),e=nodo(1,emi);s.w++;e.w++;const vie=[];
 dest.forEach(([d,et])=>nodo(3,d,et).w++);temi.forEach(t=>{const tn=nodo(2,t,t==='_'?'senza tema':(TEMI[t]||{}).nome||t);tn.w++;const c=t==='_'?'#3a4d55':colT(t);arco(s,e,c,v.id);arco(e,tn,c,v.id);dest.forEach(([d,et])=>{const dn=nodo(3,d,et);arco(tn,dn,c,v.id);vie.push([s,e,tn,dn,c])})});return vie}
function percorsoClausola(x){const s=nodo(0,'anac_pvl',(SRC.anac_pvl||{}).nome||'ANAC'),e=nodo(1,x.ente||'—'),t=nodo(2,'contratti',(TEMI.contratti||{}).nome||'contratti'),d=nodo(3,'reg:'+x.regola,x.regola+' · '+(REG[x.regola]||''));
 [s,e,t,d].forEach(n=>n.w++);const c='#ffb547';arco(e,t,c,x.voce);arco(t,d,c,x.voce);return [[s,e,t,d,c]]}
let LAY=null,SPORCO=true;
function layout(W,H){const col=[[],[],[],[]];Object.values(NODI).forEach(n=>col[n.col].push(n));const lim=[8,14,10,16];
 col.forEach((c,i)=>{c.sort((a,b)=>b.w-a.w);if(c.length>lim[i]){const altri=c.splice(lim[i]-1);const a={k:i+'|altri',col:i,id:'altri',et:`altri ${altri.length}`,w:altri.reduce((s,n)=>s+n.w,0),alias:altri};altri.forEach(n=>n.rap=a);c.push(a)}else c.forEach(n=>n.rap=null)});
 const X=[16,W*.33,W*.56,W-215],pad=22;col.forEach((c,i)=>{const tot=c.reduce((s,n)=>s+n.w,0)||1,gap=6,disp=H-pad*2-gap*(c.length-1);let y=pad;c.forEach(n=>{n.h=Math.max(4,disp*n.w/tot);n.x=X[i];n.y=y+n.h/2;y+=n.h+gap})});LAY=col;SPORCO=false}
function vero(n){return n.rap||n}
function bez(x,a,b,o,lw,c,al){x.strokeStyle=c;x.globalAlpha=al;x.lineWidth=lw;x.beginPath();const dx=(b.x-a.x)*.5;x.moveTo(a.x,a.y+o);x.bezierCurveTo(a.x+dx,a.y+o,b.x-dx,b.y+o*.6,b.x,b.y+o*.6);x.stroke()}
function pt(a,b,t,o){const dx=(b.x-a.x)*.5,p0=[a.x,a.y+o],p1=[a.x+dx,a.y+o],p2=[b.x-dx,b.y+o*.6],p3=[b.x,b.y+o*.6],u=1-t;return[u*u*u*p0[0]+3*u*u*t*p1[0]+3*u*t*t*p2[0]+t*t*t*p3[0],u*u*u*p0[1]+3*u*u*t*p1[1]+3*u*t*t*p2[1]+t*t*t*p3[1]]}
function hash(s){let h=2166136261;for(const c of s)h=Math.imul(h^c.charCodeAt(0),16777619);return((h>>>0)%1000)/1000}
function fascio(){const c=$('#fibre');if(!c.offsetWidth)return;const dpr=devicePixelRatio,W=c.offsetWidth,H=440;if(c.width!==W*dpr){c.width=W*dpr;c.height=H*dpr;SPORCO=true}
 const x=c.getContext('2d');x.setTransform(dpr,0,0,dpr,0,0);x.clearRect(0,0,W,H);if(SPORCO)layout(W,H);x.globalCompositeOperation='lighter';
 const agg={};Object.values(ARCHI).forEach(e=>{const a=vero(e.a),b=vero(e.b),k=a.k+'>'+b.k+'>'+e.col;if(!agg[k])agg[k]={a,b,col:e.col,w:0,voci:[]};agg[k].w+=e.w;agg[k].voci.push(...e.voci)});
 const sel=FILTRO;Object.values(agg).forEach(e=>{const on=!sel||e.voci.some(v=>sel.has(v));const n=Math.min(12,e.w),sp=Math.min(e.a.h,e.b.h)*.8;
  for(let i=0;i<n;i++){const o=(hash(e.a.k+e.b.k+i)-.5)*sp;bez(x,e.a,e.b,o,.6,e.col,on?.16+.5/n:.03)}if(e.w>12)bez(x,e.a,e.b,0,Math.min(10,Math.sqrt(e.w-12)),e.col,on?.18:.03)});
 x.globalCompositeOperation='source-over';const now=performance.now();
 PART=PART.filter(p=>now-p.t0<2400);PART.forEach(p=>{const t=(now-p.t0)/2400;if(t<0||t>=1)return;const seg=Math.min(2,Math.floor(t*3)),u=t*3-seg;const a=vero(p.v[seg]),b=vero(p.v[seg+1]);const[px,py]=pt(a,b,u,p.o);
  x.globalAlpha=1-t*.5;x.fillStyle=p.v[4];x.shadowColor=p.v[4];x.shadowBlur=10;x.beginPath();x.arc(px,py,2.4,0,7);x.fill();x.shadowBlur=0});
 x.globalAlpha=1;(LAY||[]).forEach((col,i)=>col.forEach(n=>{const on=!sel||(n.voci||[]).some?.(v=>sel.has(v));x.fillStyle=i===2&&n.id!=='_'&&n.id!=='altri'?colT(n.id):n.id.startsWith('inv:')?'#ff4f9a':n.id.startsWith('cat:')?'#e8d97a':n.id.startsWith('reg:')?'#ffb547':n.id==='nulla'||n.id==='_'?'#3a4d55':'#9ab6ff';
  x.globalAlpha=.9;x.fillRect(n.x-2,n.y-n.h/2,4,n.h);x.fillStyle='#cfe3e8';x.globalAlpha=FILTRO&&FILTRO.nodo===n.k?1:.8;x.font='10.5px ui-monospace,Menlo,monospace';x.textBaseline='middle';
  const lim=i===3?24:i===0?20:28,et=(n.et||'').length>lim?(n.et||'').slice(0,lim-1)+'…':n.et;x.textAlign='left';const lab=i===3?et+' · '+n.w:et;{const w=x.measureText(lab).width;x.fillStyle='rgba(5,9,11,.72)';x.fillRect(n.x+4,n.y-7,w+4,14);x.fillStyle='#cfe3e8';x.fillText(lab,n.x+6,n.y)}}));x.globalAlpha=1}
$('#fibre').onclick=ev=>{const r=ev.target.getBoundingClientRect(),mx=ev.clientX-r.left,my=ev.clientY-r.top;let hit=null;(LAY||[]).forEach(c=>c.forEach(n=>{if(Math.abs(mx-n.x)<60&&Math.abs(my-n.y)<Math.max(7,n.h/2))hit=n}));
 if(!hit){FILTRO=null;$('#gfiltro').textContent='tutto';guarda();return}const ks=new Set((hit.alias||[hit]).map(n=>n.k)),vs=new Set();Object.values(ARCHI).forEach(e=>{if(ks.has(e.a.k)||ks.has(e.b.k))e.voci.forEach(v=>vs.add(v))});vs.nodo=hit.k;FILTRO=vs;$('#gfiltro').textContent=hit.et;guarda()};
// ---------------- da guardare
function prio(v){return v.inventario&&v.inventario.length?0:v.modifica?1:v.nuova&&v.pertinente&&!(v.catalogo||[]).length?3:(v.catalogo||[]).length?4:v.pertinente?5:9}
function guarda(){const it=[];VOCI.forEach(v=>{if(FILTRO&&!FILTRO.has(v.id))return;const p=prio(v);if(p<9)it.push({p,v})});CLA.forEach(x=>{if(FILTRO&&!FILTRO.has(x.voce))return;it.push({p:2,x})});
 it.sort((a,b)=>a.p-b.p);if(!it.length){if(VOCI.length)$('#guarda').innerHTML='<p class="nota">{{t:nessun_risultato}}</p>';return}
 $('#guarda').innerHTML=it.slice(0,120).map(({p,v,x})=>{if(x)return`<div class="g" style="--c:#ffb547"><div class="tag">${x.regola} · ${esc(REG[x.regola]||'')} · da verificare</div><div class="t">${esc(x.ente)}${x.cig?' · CIG '+esc(x.cig):''}</div><div class="m">«${esc(x.testo.slice(0,180))}…» · <a href="${esc(x.link)}" target="_blank" rel="noopener">documento</a></div></div>`;
  const cat=(v.catalogo||[]).map(c=>c.chiave).join(', '),fil=[...new Set((v.catalogo||[]).map(c=>c.file))].join(', ');const tag=p===0?'ti riguarda: '+v.inventario.join(', '):p===1?'modifica o proroga un atto del catalogo: '+cat+' → ricontrollare '+fil:p===4?'cita '+cat:(p===5?'già vista · ':'nuova · ')+v.temi.map(t=>(TEMI[t]||{}).nome||t).join(', ');
  const c=p===0?'#ff4f9a':p===1||p===4?'#e8d97a':colT(v.temi[0]);return`<div class="g" style="--c:${c}"><div class="tag">${esc(tag)}</div><div class="t">${v.link?`<a href="${esc(v.link)}" target="_blank" rel="noopener">${esc(v.titolo)}</a>`:esc(v.titolo)}</div><div class="m">${esc(v.emittente)} · ${esc(v.data||'')} · ${esc((SRC[v.sorgente]||{}).nome||v.sorgente)}</div></div>`}).join('')}
// ---------------- calendario, imbuto, temi, regole
function cal(){const oggi=new Date();const g=[];for(let i=GIORNI-1;i>=0;i--){const d=new Date(oggi-i*864e5);g.push(d.toISOString().slice(0,10))}const n={};VOCI.forEach(v=>{if(v.data)n[v.data]=(n[v.data]||0)+1});const mx=Math.max(1,...g.map(d=>n[d]||0));
 $('#cal').innerHTML=g.map((d,i)=>`<div class="${i===g.length-1?'oggi':''}" title="${d}: ${n[d]||0} voci"><i style="height:${100*(n[d]||0)/mx}%"></i></div>`).join('');$('#calx').innerHTML=`<span>${g[0]}</span><span>oggi</span>`;
 const fuori=VOCI.filter(v=>v.data&&v.data<g[0]).length;$('#caln').textContent=`${GIORNI} giorni · altezza = voci pubblicate quel giorno${fuori?` · ${fuori} voci più vecchie (avvisi ANAC con data di pubblicazione anteriore)`:''}`}
function barre(sel,righe){const mx=Math.max(1,...righe.map(r=>r[1]));$(sel).innerHTML=righe.map(([e,v,c,t])=>`<div class="rr" title="${esc(t||'')}"><span>${esc(e)}</span><div class="barra"><i style="width:${100*v/mx}%;background:${c||'var(--acc)'}"></i></div><b style="text-align:right">${v}</b></div>`).join('')}
let DOC={ok:0,mano:0};
function pannelli(){barre('#imb',[['trovate',K.voci],['nuove',K.nuove],['pertinenti',K.pert],['catalogo',K.cat,'#e8d97a'],['ti riguardano',K.rig,'#ff4f9a'],['disciplinari letti',DOC.ok,'#ffb547'],['da prendere a mano',DOC.mano,'#6b7f88','link non PDF o portale con captcha'],['clausole',K.cla,'#ffb547']]);
 const t={};VOCI.forEach(v=>v.temi.forEach(x=>t[x]=(t[x]||0)+1));barre('#tem',Object.keys(TEMI).map(k=>[TEMI[k].nome,t[k]||0,TEMI[k].colore]));
 const r={};CLA.forEach(x=>r[x.regola]=(r[x.regola]||0)+1);barre('#reg',Object.keys(REG).map(k=>[k+' '+REG[k].split(' ')[0],r[k]||0,'#ffb547',REG[k]]));cal()}
// ---------------- registro e attività
const GR=[['rete','#5ccbe0',/^sentinella_rete$/],['voce','#9ab6ff',/^sentinella_voce$/],['pertinente','#7fdb8a',/^pert$/],['ti riguarda','#ff4f9a',/^rig$/],['clausola','#ffb547',/^sentinella_clausola$/],['documento','#e8d97a',/^sentinella_documento$/],['stop sito','#ff7a70',/^sentinella_host$/],['altro','#6b7f88',/./]];
const gruppo=k=>GR.findIndex(g=>g[2].test(k));
$('#lega').innerHTML=GR.map(g=>`<span><i style="background:${g[1]}"></i>${g[0]}</span>`).join('')+'<button id="audio" type="button" aria-pressed="false" style="margin-left:auto" title="Una nota per evento (altezza per tipo), un bordone che segue l\'attività">🔈 audio spento</button>';
let AC=null,BOR=null,BG=null,ULT=0;const SCALA=[523,659,784,988,330,392,110,262];
$('#audio').onclick=e=>{const b=e.currentTarget;if(AC){AC.close();AC=BOR=BG=null}else{AC=new (window.AudioContext||window.webkitAudioContext)();AC.resume&&AC.resume();BOR=AC.createOscillator();BG=AC.createGain();const f=AC.createBiquadFilter();f.type='lowpass';f.frequency.value=600;BOR.type='sawtooth';BOR.frequency.value=55;BG.gain.value=0;BOR.connect(f).connect(BG).connect(AC.destination);BOR.start()}
 b.classList.toggle('on',!!AC);b.setAttribute('aria-pressed',!!AC);b.textContent=AC?'🔊 audio acceso':'🔈 audio spento'};
function nota(g){if(!AC)return;const t=AC.currentTime;if(t-ULT<.035)return;ULT=t;const o=AC.createOscillator(),v=AC.createGain();const duro=g===6||g===3;o.type=duro?'square':'sine';o.frequency.value=SCALA[g]||440;
 v.gain.setValueAtTime(1e-4,t);v.gain.exponentialRampToValueAtTime(duro?.11:.06,t+.008);v.gain.exponentialRampToValueAtTime(1e-4,t+(duro?.3:.11));o.connect(v).connect(AC.destination);o.start(t);o.stop(t+.35)}
function log(k,m,cl){LOGN++;$('#logn').textContent=LOGN+' eventi';const L=$('#log'),d=document.createElement('div');const t=((performance.now()-T0)/1000).toFixed(1);
 d.innerHTML=`<span class="t">${t}s</span><span class="k" style="color:${GR[cl][1]}">${k}</span>${esc(m)}`;L.appendChild(d);while(L.children.length>400)L.firstChild.remove();L.scrollTop=L.scrollHeight}
let T0=performance.now();
function att(){const c=$('#att');if(!c.offsetWidth)return;const W=c.width=c.offsetWidth*devicePixelRatio,H=c.height=40*devicePixelRatio,x=c.getContext('2d');const now=performance.now(),B=60,span=15000;
 const hg=Array.from({length:B},()=>new Array(GR.length).fill(0)),h=new Array(B).fill(0);TS=TS.filter(t=>now-t.t<span);TS.forEach(t=>{const i=Math.min(B-1,Math.floor((span-(now-t.t))/span*B));h[i]++;hg[i][t.g]++});const mx=Math.max(4,...h);
 hg.forEach((col,i)=>{let y=H;x.globalAlpha=.35+.65*i/B;col.forEach((v,g)=>{if(!v)return;const bh=v/mx*(H-3);x.fillStyle=GR[g][1];x.fillRect(i*W/B+1,y-bh,W/B-2,bh);y-=bh})});
 if(BG){const r=(h[B-1]+h[B-2]+h[B-3])/3/mx;BG.gain.setTargetAtTime(r>0?.015+.05*r:0,AC.currentTime,.15);BOR.frequency.setTargetAtTime(55+165*r,AC.currentTime,.2)}}
// ---------------- eventi
let PANN=0;
function ev(e){const k=e.tipo;let g=gruppo(k),m='';
 switch(k){
 case 'sentinella_avvio':TEMI=e.temi||{};GIORNI=e.giorni||7;(e.sorgenti||[]).forEach(s=>{SRC[s.id]={...s,stato:'',voci:0,nuove:0,pert:0,req:0,cache:0,ts:[]};cardSrc(s.id)});
  $('#legf').innerHTML=Object.values(TEMI).map(t=>`<span><i style="background:${t.colore}"></i>${esc(t.nome)}</span>`).join('')+'<span><i style="background:#ff4f9a"></i>inventario</span><span><i style="background:#e8d97a"></i>catalogo BISSO</span><span><i style="background:#ffb547"></i>regole R1–R6</span>';
  m=`${(e.sorgenti||[]).length} sorgenti · ultimi ${e.giorni} giorni · ${e.catalogo} atti nel catalogo · ${e.inventario} voci d'inventario${e.offline?' · solo cache':''}`;break;
 case 'sentinella_sorgente':if(SRC[e.id]){SRC[e.id].stato=e.stato;cardSrc(e.id)}m=`${e.nome} · ${e.stato}${e.voci!=null?` · ${e.voci} voci, ${e.nuove} nuove, ${e.pertinenti} pertinenti`:''}`;break;
 case 'sentinella_rete':{if(typeof OS!=='undefined'&&e.host){OS.arch[e.host]=1;OS.imp.push({h:e.host,t0:performance.now(),c:e.cache?'#7fdb8a':'#5ccbe0'})}const h=HOST[e.host]||(HOST[e.host]={nome:e.host,richieste:0,cache:0,attesa:0,massimo:e.massimo,ultimo:'',fermo:''});h.massimo=e.massimo;if(e.cache){h.cache++;K.cache++}else{h.richieste=e.richieste;K.req++;h.attesa+=e.attesa_ms||0}h.ultimo=String(e.stato);
  const s=SRC[e.sorgente];if(s){e.cache?s.cache++:s.req++;s.ts.push({t:performance.now()});cardSrc(e.sorgente)}disegnaHost();m=`${e.cache?'cache':e.stato} · ${e.host} · ${e.attesa_ms?'attesa '+e.attesa_ms+' ms · ':''}${(e.url||'').slice(0,90)}`;break}
 case 'sentinella_host':{const h=HOST[e.host];if(h){h.fermo=e.motivo;disegnaHost()}m=`${e.host} fermato: ${e.motivo}`;break}
 case 'sentinella_voce':{const v={...e};VOCI.push(v);K.voci++;if(v.nuova)K.nuove++;if(v.pertinente)K.pert++;if(v.inventario.length){K.rig++;g=3}else if(v.pertinente)g=2;if(v.catalogo.length)K.cat++;
  const s=SRC[v.sorgente];if(s){s.voci++;s.nuove+=v.nuova;s.pert+=v.pertinente;s.ts.push({t:performance.now()});cardSrc(v.sorgente)}
  const vie=percorso(v);SPORCO=true;vie.slice(0,3).forEach((p,i)=>PART.push({v:p,t0:performance.now()+i*90,o:(hash(v.id)-.5)*10}));m=`${v.nuova?'NUOVA · ':''}${v.emittente} · ${v.titolo}`;break}
 case 'sentinella_documento':m=`${e.esito}${e.clausole!=null?` · ${e.clausole} clausole · testo ${e.testo_vigente}`:''} · ${(e.link||'').slice(0,70)}`;if(e.esito==='analizzato')DOC.ok++;else DOC.mano++;break;
 case 'sentinella_clausola':CLA.push(e);K.cla++;percorsoClausola(e).forEach(p=>PART.push({v:p,t0:performance.now(),o:0}));SPORCO=true;m=`${e.regola} · ${e.ente} · «${(e.testo||'').slice(0,80)}»`;break;
 case 'sentinella_fine':m=`fine · ${e.voci} voci, ${e.nuove} nuove, ${e.pertinenti} pertinenti, ${e.ti_riguarda} ti riguardano, ${e.catalogo} citano il catalogo, ${e.clausole} clausole`;$('#sub').textContent=(LIVE?'scansione finita':'replay di una scansione')+' · '+new Date().toLocaleString('it-IT');if($('#vai'))$('#vai').disabled=false;break;
 default:if(!k.startsWith('sentinella_'))return;m=JSON.stringify(e).slice(0,140)}
 TS.push({t:performance.now(),g});nota(g);log(k.replace('sentinella_',''),m,g);kpi();clearTimeout(PANN);PANN=setTimeout(()=>{pannelli();guarda()},120)}

// ================= osservatorio (solo dal vivo)
const OS={conf:null,anelli:[],el:[],sat:null,rx:[],ult:null,arch:{},imp:[]};let VIEW={l0:14,f0:28,drag:null,ferma:0},SWEEP0=performance.now();
const RAD=Math.PI/180,MU=398600.4418,RE=6378.137,J2=1.08263e-3;
function proietta(lon,lat,k){const l=(lon-VIEW.l0)*RAD,f=lat*RAD,f0=VIEW.f0*RAD;const X=Math.cos(f)*Math.sin(l),Y=Math.cos(f0)*Math.sin(f)-Math.sin(f0)*Math.cos(f)*Math.cos(l),Z=Math.sin(f0)*Math.sin(f)+Math.cos(f0)*Math.cos(f)*Math.cos(l);k=k||1;return[X*k,Y*k,Z,(Z>0)||((X*X+Y*Y)*k*k>1)]}
function gmst(ms){const jd=ms/864e5+2440587.5;return ((280.46061837+360.98564736629*(jd-2451545))%360+360)%360}
function propaga(now){const g=gmst(now),n=OS.el.length;if(!OS.sat||OS.sat.length!==n*3)OS.sat=new Float32Array(n*3);
 for(let i=0;i<n;i++){const[ep,mm,e,inc,raan,argp,M0]=OS.el[i];const nr=mm*2*Math.PI/86400,a=Math.cbrt(MU/(nr*nr)),dt=(now-ep)/1000,ii=inc*RAD,p=a*(1-e*e),f=1.5*nr*J2*(RE/p)**2;
  const W=raan*RAD-f*Math.cos(ii)*dt,w=argp*RAD+f*.5*(5*Math.cos(ii)**2-1)*dt,M=M0*RAD+nr*dt;let E=M;for(let k=0;k<3;k++)E=M+e*Math.sin(E);
  const nu=2*Math.atan2(Math.sqrt(1+e)*Math.sin(E/2),Math.sqrt(1-e)*Math.cos(E/2)),u=w+nu,r=a*(1-e*Math.cos(E));
  const x=Math.cos(W)*Math.cos(u)-Math.sin(W)*Math.sin(u)*Math.cos(ii),y=Math.sin(W)*Math.cos(u)+Math.cos(W)*Math.sin(u)*Math.cos(ii),z=Math.sin(u)*Math.sin(ii);
  OS.sat[i*3]=((Math.atan2(y,x)/RAD-g)%360+540)%360-180;OS.sat[i*3+1]=Math.asin(z)/RAD;OS.sat[i*3+2]=r/RE}}
function slerp(a,b,t){const A=[Math.cos(a[1]*RAD)*Math.cos(a[0]*RAD),Math.cos(a[1]*RAD)*Math.sin(a[0]*RAD),Math.sin(a[1]*RAD)],B=[Math.cos(b[1]*RAD)*Math.cos(b[0]*RAD),Math.cos(b[1]*RAD)*Math.sin(b[0]*RAD),Math.sin(b[1]*RAD)];
 const d=Math.acos(Math.min(1,A[0]*B[0]+A[1]*B[1]+A[2]*B[2]))||1e-6,s1=Math.sin((1-t)*d)/Math.sin(d),s2=Math.sin(t*d)/Math.sin(d),P=[A[0]*s1+B[0]*s2,A[1]*s1+B[1]*s2,A[2]*s1+B[2]*s2];return[Math.atan2(P[1],P[0])/RAD,Math.asin(P[2])/RAD]}
function globo(){const c=$('#globo');if(!c||!c.offsetWidth||!OS.conf)return;const dpr=devicePixelRatio,W=c.offsetWidth,H=330;if(c.width!==W*dpr){c.width=W*dpr;c.height=H*dpr}
 const x=c.getContext('2d');x.setTransform(dpr,0,0,dpr,0,0);x.clearRect(0,0,W,H);const R=Math.min(W,H)/2-22,cx=W/2,cy=H/2,now=performance.now();
 if(!VIEW.drag&&now>VIEW.ferma)VIEW.l0=(VIEW.l0+.04)%360;
 const P=(lon,lat,k)=>{const[a,b,z,v]=proietta(lon,lat,k);return[cx+a*R,cy-b*R,v]};
 const g=x.createRadialGradient(cx-R*.3,cy-R*.3,R*.1,cx,cy,R);g.addColorStop(0,'#0d2229');g.addColorStop(1,'#050b0d');x.fillStyle=g;x.beginPath();x.arc(cx,cy,R,0,7);x.fill();x.strokeStyle='#1d3a43';x.lineWidth=1;x.stroke();
 x.strokeStyle='#12262d';x.lineWidth=.6;for(let lo=-180;lo<180;lo+=30){x.beginPath();let on=false;for(let la=-90;la<=90;la+=5){const[a,b,v]=P(lo,la);if(v){on?x.lineTo(a,b):x.moveTo(a,b);on=true}else on=false}x.stroke()}
 for(let la=-60;la<=60;la+=30){x.beginPath();let on=false;for(let lo=-180;lo<=180;lo+=5){const[a,b,v]=P(lo,la);if(v){on?x.lineTo(a,b):x.moveTo(a,b);on=true}else on=false}x.stroke()}
 x.strokeStyle='#2f7f8f';x.lineWidth=.8;OS.anelli.forEach(r=>{x.beginPath();let on=false;for(let i=0;i<r.length;i+=2){const[a,b,v]=P(r[i],r[i+1]);if(v){on?x.lineTo(a,b):x.moveTo(a,b);on=true}else on=false}x.stroke()});
 // spazzata del radar
 const ang=((now-SWEEP0)/6000*2*Math.PI)%(2*Math.PI);if(x.createConicGradient){const cg=x.createConicGradient(ang-.9,cx,cy);cg.addColorStop(0,'rgba(92,203,224,0)');cg.addColorStop(.143,'rgba(92,203,224,.16)');cg.addColorStop(.1435,'rgba(92,203,224,0)');cg.addColorStop(1,'rgba(92,203,224,0)');x.fillStyle=cg;x.beginPath();x.arc(cx,cy,R*1.12,0,7);x.fill()}
 // satelliti
 if(OS.sat){x.fillStyle='#9ab6ff';for(let i=0;i<OS.sat.length;i+=3){const[a,b,v]=P(OS.sat[i],OS.sat[i+1],OS.sat[i+2]);if(!v)continue;let d=Math.atan2(b-cy,a-cx)-ang;d=((d%(2*Math.PI))+2*Math.PI)%(2*Math.PI);x.globalAlpha=d>2*Math.PI-.9?.95:.32;x.fillRect(a-.6,b-.6,1.3,1.3)}x.globalAlpha=1}
 // archi sede → siti interrogati, impulsi sulle richieste
 const sd=[OS.conf.sede.lon,OS.conf.sede.lat];Object.entries(OS.arch).forEach(([h,info])=>{const L=OS.conf.luoghi[h];if(!L)return;const b=[L[2],L[1]];x.strokeStyle='#5ccbe0';x.globalAlpha=.35;x.lineWidth=1;x.beginPath();let on=false;
  for(let t=0;t<=1.0001;t+=.04){const[lo,la]=slerp(sd,b,t);const[px,py,v]=P(lo,la,1+.12*Math.sin(Math.PI*t));if(v){on?x.lineTo(px,py):x.moveTo(px,py);on=true}else on=false}x.stroke();x.globalAlpha=1;
  const[px,py,v]=P(b[0],b[1]);if(v){x.fillStyle='#5ccbe0';x.beginPath();x.arc(px,py,2.5,0,7);x.fill();x.font='10px ui-monospace,Menlo,monospace';x.fillText(L[0],px+5,py-4)}});
 OS.imp=OS.imp.filter(q=>now-q.t0<1400);OS.imp.forEach(q=>{const L=OS.conf.luoghi[q.h];if(!L)return;const t=(now-q.t0)/1400,[lo,la]=slerp(sd,[L[2],L[1]],t),[px,py,v]=P(lo,la,1+.12*Math.sin(Math.PI*t));if(!v)return;x.fillStyle=q.c;x.shadowColor=q.c;x.shadowBlur=10;x.beginPath();x.arc(px,py,2.8,0,7);x.fill();x.shadowBlur=0});
 const AT=((OS.cf||{}).attacchi||[]).filter(q=>q.lat!=null&&q.da!=='IT'),amx=Math.max(1,...AT.map(q=>q.valore)),it=[12.5,41.9];
 AT.forEach((q,k)=>{const o=[q.lon,q.lat];x.strokeStyle='#ff7a70';x.globalAlpha=.25+.45*q.valore/amx;x.lineWidth=.6+2.4*q.valore/amx;x.beginPath();let on=false;
  for(let t=0;t<=1.0001;t+=.03){const[lo,la]=slerp(o,it,t);const[px,py,v]=P(lo,la,1+.18*Math.sin(Math.PI*t));if(v){on?x.lineTo(px,py):x.moveTo(px,py);on=true}else on=false}x.stroke();x.globalAlpha=1;
  const per=2600+k*170,t=((now+k*500)%per)/per,[lo,la]=slerp(o,it,t),[px,py,v]=P(lo,la,1+.18*Math.sin(Math.PI*t));if(v){x.fillStyle='#ff7a70';x.shadowColor='#ff7a70';x.shadowBlur=8;x.beginPath();x.arc(px,py,1.8+1.6*q.valore/amx,0,7);x.fill();x.shadowBlur=0}
  const[ox,oy,ov]=P(o[0],o[1]);if(ov&&q.valore/amx>.25){x.fillStyle='#ff9a90';x.font='9.5px ui-monospace,Menlo,monospace';x.fillText(q.da,ox+4,oy-3)}});
 const[sx,sy,sv]=P(sd[0],sd[1]);if(sv){const pul=2+1.5*Math.sin(now/300);x.strokeStyle='#ffb547';x.beginPath();x.arc(sx,sy,4+pul,0,7);x.stroke();x.fillStyle='#ffb547';x.beginPath();x.arc(sx,sy,2.6,0,7);x.fill();x.font='10px ui-monospace,Menlo,monospace';x.fillText(OS.conf.sede.nome,sx+8,sy+12)}
 if(RADAR&&MODI[MODO]==='radar'&&Math.floor((now-SWEEP0)/6000)!==RADAR.giro){RADAR.giro=Math.floor((now-SWEEP0)/6000);eco()}}
(()=>{const c=$('#globo');if(!c)return;c.onpointerdown=e=>{VIEW.drag=[e.clientX,e.clientY,VIEW.l0,VIEW.f0];c.setPointerCapture(e.pointerId);c.style.cursor='grabbing'};
 c.onpointermove=e=>{if(!VIEW.drag)return;VIEW.l0=VIEW.drag[2]-(e.clientX-VIEW.drag[0])*.4;VIEW.f0=Math.max(-80,Math.min(80,VIEW.drag[3]+(e.clientY-VIEW.drag[1])*.4))};
 c.onpointerup=()=>{VIEW.drag=null;VIEW.ferma=performance.now()+8000;c.style.cursor='grab'}})();
// radar: un fruscio appena udibile e un'eco a ogni giro della spazzata
let RADAR=null;
function eco(){if(!RADAR)return;const A=RADAR.ac,t=A.currentTime,o=A.createOscillator(),v=A.createGain();o.type='sine';o.frequency.setValueAtTime(1350,t);o.frequency.exponentialRampToValueAtTime(820,t+1.2);
 v.gain.setValueAtTime(1e-4,t);v.gain.exponentialRampToValueAtTime(.09,t+.02);v.gain.exponentialRampToValueAtTime(1e-4,t+1.4);o.connect(v).connect(RADAR.eco);o.start(t);o.stop(t+1.5)}
// modi del suono: spento → radar (fruscio + eco a ogni giro) → calcolatore (brevi raffiche di bip da elaboratore anni '70)
const MODI=['spento','radar','calcolatore'];let MODO=0,CALC=null;
function audioRadar(){const A=new (window.AudioContext||window.webkitAudioContext)();A.resume&&A.resume();
 const buf=A.createBuffer(1,A.sampleRate*2,A.sampleRate),d=buf.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;const nz=A.createBufferSource();nz.buffer=buf;nz.loop=true;
 const bp=A.createBiquadFilter();bp.type='bandpass';bp.frequency.value=380;bp.Q.value=.8;const gn=A.createGain();gn.gain.value=MODI[MODO]==='radar'?.012:.004;nz.connect(bp).connect(gn).connect(A.destination);nz.start();
 const dl=A.createDelay(1),fb=A.createGain(),mix=A.createGain();dl.delayTime.value=.28;fb.gain.value=.32;mix.connect(A.destination);mix.connect(dl);dl.connect(fb).connect(dl);dl.connect(A.destination);
 return{ac:A,eco:mix,giro:-1}}
function bip(A,t,f,dur,g,tipo){const o=A.createOscillator(),v=A.createGain(),lp=A.createBiquadFilter();lp.type='lowpass';lp.frequency.value=2600;o.type=tipo||'square';o.frequency.setValueAtTime(f,t);
 v.gain.setValueAtTime(0,t);v.gain.linearRampToValueAtTime(g,t+.004);v.gain.setValueAtTime(g,t+dur-.008);v.gain.linearRampToValueAtTime(0,t+dur);o.connect(lp).connect(v).connect(A.destination);o.start(t);o.stop(t+dur+.02)}
const NOTE=[587,659,784,880,988,1175,1319,1568,1760];
function raffica(){if(!RADAR||MODI[MODO]!=='calcolatore')return;const A=RADAR.ac;let t=A.currentTime+.02;const n=5+Math.floor(Math.random()*10);
 for(let i=0;i<n;i++){const d=.04+Math.random()*.035;bip(A,t,NOTE[Math.floor(Math.random()*NOTE.length)]*(Math.random()<.15?.5:1),d,.028,'square');t+=d+.018+Math.random()*.03}
 if(Math.random()<.35)bip(A,t+.04,NOTE[Math.floor(Math.random()*4)],.22+Math.random()*.15,.02,'triangle');
 const vivo=TS.filter(q=>performance.now()-q.t<3000).length;CALC=setTimeout(raffica,(vivo?700:1600)+Math.random()*(vivo?900:2200))}
$('#radar')&&($('#radar').onclick=e=>{const b=e.currentTarget;MODO=(MODO+1)%MODI.length;if(RADAR){RADAR.ac.close();RADAR=null}clearTimeout(CALC);
 if(MODI[MODO]!=='spento'){RADAR=audioRadar();if(MODI[MODO]==='radar')setTimeout(eco,50);else raffica()}
 b.classList.toggle('on',MODO>0);b.setAttribute('aria-pressed',MODO>0);b.textContent=['📡 suono spento','📡 radar','🖥 calcolatore'][MODO]});
// Internet in Italia (Cloudflare Radar)
OS.cf=null;
async function radarCF(){try{const j=await fetch('/sentinella/oss/radar').then(r=>r.json());OS.cf=j;
 if(j.errore){$('#tnota').textContent=j.errore==='token'?'token mancante':'errore: '+j.errore;$('#att7').innerHTML=j.aiuto?`<p class="nota" style="color:var(--warn)">${esc(j.aiuto)}</p>`:'';if(j.errore==='token')return}
 $('#tnota').textContent='Cloudflare Radar · '+(j.letto||'').replace('T',' ').slice(0,16);
 const v=(j.traffico||{}).v||[];if(v.length>96){const ora=v[v.length-1],ieri=v[v.length-97];$('#tval').textContent=`adesso ${(ora*100).toFixed(0)} · ieri a quest'ora ${(ieri*100).toFixed(0)} (${ora>=ieri?'+':''}${((ora/ieri-1)*100).toFixed(0)}%)`}
 const A=(j.attacchi||[]).slice(0,8),mx=Math.max(...A.map(x=>x.valore),1);
 $('#att7').innerHTML=A.length?'<div class="nota" style="margin-bottom:2px">origine degli attacchi web verso l\'Italia, ultime 24 ore</div>'+A.map(x=>`<div class="rr"><span>${esc(x.nome)}</span><div class="barra"><i style="width:${100*x.valore/mx}%;background:#ff7a70"></i></div><b style="text-align:right">${x.valore.toFixed(1)}%</b></div>`).join(''):''}catch(_){}}
function traf(){const c=$('#traf');if(!c||!c.offsetWidth)return;const dpr=devicePixelRatio,W=c.offsetWidth,H=150;if(c.width!==W*dpr){c.width=W*dpr;c.height=H*dpr;c.style.height=H+'px'}const x=c.getContext('2d');x.setTransform(dpr,0,0,dpr,0,0);x.clearRect(0,0,W,H);
 const v=((OS.cf||{}).traffico||{}).v||[],t=((OS.cf||{}).traffico||{}).t||[];x.strokeStyle='#12262d';x.lineWidth=1;for(let i=1;i<4;i++){x.beginPath();x.moveTo(0,H*i/4);x.lineTo(W,H*i/4);x.stroke()}
 if(!v.length){x.fillStyle='#6f8790';x.font='11px ui-monospace,Menlo,monospace';x.fillText(OS.cf&&OS.cf.errore==='token'?'serve un token Cloudflare (vedi sotto)':'in attesa di Cloudflare Radar…',8,H/2);return}
 const mx=Math.max(...v)*1.08,px=i=>i/(v.length-1)*W,py=y=>H-4-y/mx*(H-10);
 if(v.length>96){x.beginPath();v.slice(0,v.length-96).forEach((y,i)=>{const X=px(i+96);i?x.lineTo(X,py(y)):x.moveTo(X,py(y))});x.strokeStyle='#5ccbe0';x.globalAlpha=.25;x.setLineDash([3,3]);x.stroke();x.setLineDash([]);x.globalAlpha=1}
 x.beginPath();v.forEach((y,i)=>i?x.lineTo(px(i),py(y)):x.moveTo(px(i),py(y)));x.strokeStyle='#5ccbe0';x.lineWidth=1.4;x.stroke();x.lineTo(W,H);x.lineTo(0,H);x.closePath();x.globalAlpha=.12;x.fillStyle='#5ccbe0';x.fill();x.globalAlpha=1;
 const sc=((performance.now()/40)%W);x.fillStyle='rgba(92,203,224,.5)';x.fillRect(sc,0,1,H);
 x.fillStyle='#6f8790';x.font='10px ui-monospace,Menlo,monospace';if(t.length){x.fillText(t[0].slice(5,16).replace('T',' '),4,H-4);x.textAlign='right';x.fillText('adesso',W-4,H-4);x.textAlign='left'}x.fillText('tratteggio: stesso orario, il giorno prima',4,12)}
// polso
async function polso(){try{const j=await fetch('/sentinella/oss/polso').then(r=>r.json());$('#polso').innerHTML=j.siti.map(s=>{const h=s.storia,u=h[h.length-1],ok=u&&u.stato>=200&&u.stato<400,cert=u&&/certificat|catena|TLS/.test(String(u.stato));
 const mx=Math.max(400,...h.map(q=>q.ms)),pts=h.map((q,i)=>`${(i/(Math.max(1,h.length-1)))*100},${18-q.ms/mx*16}`).join(' ');
 return`<div class="pol" title="${esc(s.url)}"><span><i class="dot ${u?(ok?'ok':cert?'wa':'ko'):''}"></i>${esc(s.nome)}</span><svg viewBox="0 0 100 18" preserveAspectRatio="none"><polyline points="${pts}" fill="none" stroke="${ok?'#5ccbe0':cert?'#ffb547':'#ff7a70'}" stroke-width="1.2" vector-effect="non-scaling-stroke"/></svg><b title="${u&&!ok?esc(String(u.stato)):''}" style="${cert?'color:#ffb547':''}">${u?(ok?u.ms+' ms':esc(String(u.stato))):'—'}</b></div>`}).join('')}catch(_){}}
// notizie
async function notizie(){try{const inv=($('#inv')||{}).value||'';const j=await fetch('/sentinella/oss/notizie?inventario='+encodeURIComponent(inv)).then(r=>r.json());if(!j.voci||!j.voci.length)return;
 const h=j.voci.map(v=>`<a href="${esc(v.link)}" target="_blank" rel="noopener" class="${v.inventario.length?'rig':''} ${v.ransomware?'rw':''}"><b>${esc(v.fonte.split('·')[0].trim())}${v.inventario.length?' · TI RIGUARDA':''}${v.ransomware?' · ransomware':''}</b>${esc(v.data)} · ${esc(v.titolo)}</a>`).join('');
 const n=$('#nastro');n.innerHTML=h+h;n.style.setProperty('--dur',Math.max(60,j.voci.length*7)+'s');$('#tick').style.display='block'}catch(_){}}
async function avviaSat(){try{const s=await fetch('/sentinella/oss/satelliti').then(r=>r.json());if(s.el&&s.el.length){OS.el=s.el;$('#gnota').textContent=`${OS.el.length} satelliti Starlink · elementi del ${(s.consultata||'').slice(0,16).replace('T',' ')}`;$('#snota').textContent=s.nota||$('#snota').textContent;propaga(Date.now());setInterval(()=>propaga(Date.now()),1000)}else setTimeout(avviaSat,20*60000)}catch(_){}}
async function avviaOss(){$('#oss').style.display='grid';try{OS.conf=await fetch('/sentinella/oss/config').then(r=>r.json());OS.anelli=(await fetch('/sentinella/oss/terre').then(r=>r.json())).anelli}catch(_){}
 radarCF();setInterval(radarCF,15*60000);polso();setInterval(polso,15000);notizie();setInterval(notizie,600000);
 try{const s=await fetch('/sentinella/oss/satelliti').then(r=>r.json());OS.el=s.el||[];$('#gnota').textContent=OS.el.length?`${OS.el.length} satelliti Starlink · elementi del ${(s.consultata||'').slice(0,16).replace('T',' ')}`:'satelliti non disponibili ('+s.stato+')';if(s.nota)$('#snota').textContent=s.nota;if(!OS.el.length)setTimeout(avviaSat,20*60000);if(OS.el.length){propaga(Date.now());setInterval(()=>propaga(Date.now()),1000)}}catch(_){}}
(function giro(){spark();fascio();att();if(LIVE){globo();traf()}requestAnimationFrame(giro)})();
if(LIVE)avviaOss();
// ---------------- dal vivo o in replay
if(LIVE){$('#pform').style.display='block';$('#fsrc').innerHTML=CONF.sorgenti.map(s=>`<label title="${esc(s.url)}"><input type="checkbox" value="${s.id}" checked> ${esc(s.nome)}${s.verificato===false?' <span style="color:var(--warn)">(da verificare)</span>':''}</label>`).join(' ');
 let ES=null;$('#vai').onclick=async()=>{$('#vai').disabled=true;$('#stato').textContent='';[TEMI,SRC,HOST,NODI,ARCHI]=[{},{},{},{},{}];VOCI=[];CLA=[];PART=[];FILTRO=null;DOC={ok:0,mano:0};for(const k in K)K[k]=0;LOGN=0;$('#src').innerHTML='';$('#log').innerHTML='';$('#host').innerHTML='';T0=performance.now();
  const n=await fetch('/flusso-pos').then(r=>r.json()).then(j=>j.prossimo).catch(()=>0);if(ES)ES.close();ES=new EventSource('/flusso?da='+n);ES.onmessage=x=>{try{ev(JSON.parse(x.data))}catch(_){}};
  const cfg={sorgenti:[...document.querySelectorAll('#fsrc input:checked')].map(i=>i.value),giorni:+$('#giorni').value,parole:$('#parole').value.split(',').map(s=>s.trim()).filter(Boolean),max_disciplinari:+$('#maxd').value,inventario:$('#inv').value.trim(),offline:$('#off').checked};
  try{const r=await fetch('/sentinella/avvia',{method:'POST',body:JSON.stringify(cfg)});const j=await r.json();if(!r.ok)throw new Error(j.errore);$('#stato').innerHTML=`report salvato: <a href="${j.report}" target="_blank">${esc(j.cartella)}</a>`}
  catch(x){$('#stato').innerHTML='<span style="color:var(--ko)">'+esc(x.message)+'</span>'}finally{$('#vai').disabled=false;setTimeout(()=>ES&&ES.close(),1500)}}}
else if(EVENTI.length){const t0=EVENTI[0].t_us||0,tf=(EVENTI[EVENTI.length-1].t_us||0)-t0,sc=tf>0?Math.min(20e6,Math.max(12e6,tf))/tf:1;$('#sub').textContent='replay di una scansione';
 EVENTI.forEach(e=>setTimeout(()=>ev(e),((e.t_us||0)-t0)*sc/1000))}
</script></body></html>"""


def testi() -> dict:
    """Testi predefiniti (dati/sentinella_testi.json) con le modifiche dell'utente (~/.bisso/sentinella_testi.json)."""
    from pathlib import Path
    base = json.loads((Path(__file__).parent / "dati" / "sentinella_testi.json").read_text(encoding="utf-8"))
    mio = Path.home() / ".bisso" / "sentinella_testi.json"
    try:
        utente = json.loads(mio.read_text(encoding="utf-8"))
        base.update({k: v for k, v in utente.items() if k in base and isinstance(v, str)})
    except (OSError, ValueError):
        pass
    return base


def _con_testi(html_: str) -> str:
    import html
    import re
    t = testi()
    return re.sub(r"\{\{t:([a-z0-9_]+)\}\}", lambda m: html.escape(t.get(m.group(1), m.group(1)), quote=True), html_)


def pagina(eventi: list[dict] | None = None, live: bool = False) -> str:
    from .sentinella import CONFIG
    conf = {"sorgenti": [{k: s.get(k) for k in ("id", "nome", "url", "verificato")} for s in CONFIG["sorgenti"]]}
    dati = json.dumps(eventi or [], ensure_ascii=False).replace("</", "<\\/")
    return (_con_testi(_PAGINA).replace("__EVENTI__", dati).replace("__LIVE__", "true" if live else "false")
            .replace("__CONF__", json.dumps(conf, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__MODO__", "dal vivo" if live else "report") + f"<!-- BISSO {__version__} -->")
