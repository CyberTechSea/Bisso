"""Regia: pagina animata che RIPRODUCE una traccia reale e la RIELABORA con altri algoritmi e soglie.

Ogni segno sullo schermo corrisponde a un evento della traccia. Rielabora ricalcola nel browser, sui testi
incorporati nella traccia, con le stesse formule di confronto.py (verificate dai test di parità).
"""
from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .modello import TIPI


def genera(eventi: list[dict], out: Path, titolo: str = "") -> Path:
    dati = json.dumps(eventi, ensure_ascii=False).replace("</", "<\\/")
    tipi = json.dumps({k: {"e": v["etichetta"], "c": v["critico"]} for k, v in TIPI.items()}, ensure_ascii=False)
    conf = Path(__file__).with_name("confronto.js").read_text(encoding="utf-8").split("if (typeof module")[0]
    pagina = (PAGINA.replace("/*__CONFRONTO__*/", conf).replace("/*__TIPI__*/null", tipi)
              .replace("/*__DATI__*/null", dati).replace("__TITOLO__", html.escape(titolo or "verifica in diretta")))
    Path(out).write_text(pagina, encoding="utf-8")
    return Path(out)


PAGINA = r"""<!DOCTYPE html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BISSO · __TITOLO__</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;600&display=swap" rel="stylesheet">
<style>
/* VOICE: sala di controllo sobria · IDEA: banco di lettura con testina · PICTURE: bande dei documenti in scala reale,
   citazioni accese nel punto esatto, archi tra prove dello stesso rilievo · COLOUR: notte ardesia, una tinta per tipo
   di incoerenza · TYPE: IBM Plex Sans + Mono · LAYOUT: banco e rilievi, Rielabora, poi traccia, tracciabilità e percorso. */
:root{--bg:#0a0f13;--pan:#10181e;--line:#1f2c34;--ink:#d9e4e8;--mute:#7d929c;--acc:#4fd1e0;--ko:#ff5d52;--ok:#6fdc8c;--warn:#ffb547}
*{box-sizing:border-box;min-width:0}html,body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 "IBM Plex Sans",system-ui,sans-serif;overflow-x:clip}
header{display:flex;flex-wrap:wrap;gap:10px 18px;align-items:center;padding:12px 16px;border-bottom:1px solid var(--line)}
header h1{font-size:17px;margin:0;font-weight:600}header h1 b{color:var(--acc);font-weight:600}
.run{font:12px "IBM Plex Mono",monospace;color:var(--mute)}.run b{color:var(--ink)}
.ctl{margin-left:auto;display:flex;gap:6px;align-items:center;flex-wrap:wrap}
button{background:var(--pan);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:7px 11px;font:inherit;cursor:pointer;min-height:36px}
button:hover{border-color:var(--acc)}button.on{background:var(--acc);color:#04161a;border-color:var(--acc)}button:focus-visible,select:focus-visible,input:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.grid{display:grid;grid-template-columns:minmax(0,1.9fr) minmax(0,1fr);gap:12px;padding:12px 16px}
.pan{background:var(--pan);border:1px solid var(--line);border-radius:10px;padding:10px 12px;position:relative;overflow:hidden}
.pan h2{font:600 11px/1 "IBM Plex Mono",monospace;letter-spacing:.08em;color:var(--mute);margin:0 0 8px;display:flex;justify-content:space-between;gap:8px}
#svg{width:100%;height:auto;display:block}
.kpis{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:10px}
.kpis div{border:1px solid var(--line);border-radius:8px;padding:8px 10px}.kpis b{display:block;font:600 22px/1.1 "IBM Plex Mono",monospace}.kpis span{font-size:12px;color:var(--mute)}
#k4{color:var(--ko)}
#feed{max-height:560px;overflow:auto;display:flex;flex-direction:column;gap:6px}
.card{border:1px solid var(--line);border-left:3px solid var(--c,var(--acc));border-radius:6px;padding:7px 9px;animation:in .35s ease;cursor:pointer}
.card .h{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font:600 11px/1.2 "IBM Plex Mono",monospace;color:var(--mute)}
.card .t{margin-top:4px;font-size:13px}.st{margin-left:auto}.st.ok{color:var(--ok)}.st.ko{color:var(--ko)}.st.ex{color:var(--warn)}
.crit{color:#fff;background:var(--ko);border-radius:3px;padding:1px 5px}
@keyframes in{from{opacity:0;transform:translateY(-6px)}}
.rie{margin:0 16px 12px}.rgrid{display:grid;grid-template-columns:minmax(0,.9fr) minmax(0,1.1fr) minmax(0,1.1fr) minmax(0,1fr);gap:14px;align-items:start}
.rctl{display:flex;flex-direction:column;gap:6px}.rctl label{font-size:12px;color:var(--mute)}
select{width:100%;min-height:36px;background:var(--pan);color:var(--ink);border:1px solid var(--line);border-radius:6px;font:inherit;font-size:16px;padding:4px 6px}
input[type=range]{width:100%;accent-color:var(--acc)}.chk{display:flex;gap:8px;align-items:center;font-size:13px;color:var(--ink)}.chk input{width:18px;height:18px;accent-color:var(--acc)}
.sub{font-size:12px;color:var(--mute);margin-bottom:4px}#rsens,#rhist{width:100%;height:auto;display:block}
#rdiff{font:12px "IBM Plex Mono",monospace;max-height:190px;overflow:auto;color:var(--mute)}#rdiff div{padding:3px 0;border-bottom:1px solid var(--line)}#rdiff b{color:var(--ink)}
.low{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr) minmax(0,1fr);gap:12px;padding:0 16px 16px}
#log{height:280px;overflow:auto;font:12px/1.5 "IBM Plex Mono",monospace;color:var(--mute);white-space:pre-wrap;word-break:break-word}
#log div{cursor:pointer}#log div:hover{color:var(--ink)}#log .ok{color:var(--ok)}#log .ko{color:var(--ko)}#log .hd{color:var(--acc)}
.tr{display:grid;gap:3px;font-size:12px}.tr span{padding:4px 5px;border-radius:4px;background:#141f26;text-align:center;font:11px "IBM Plex Mono",monospace;transition:background .3s}
.tr span.h{background:none;color:var(--mute);text-align:left}.tr .cop{background:#16382a;color:var(--ok)}.tr .nt{background:#3a1b1b;color:var(--ko)}.tr .con{background:#3d2a10;color:var(--warn)}
#perc{font-size:13px;display:flex;flex-direction:column;gap:5px;max-height:280px;overflow:auto}#perc div{display:grid;grid-template-columns:28px minmax(0,1fr);gap:6px;cursor:pointer}
#perc i{font:600 12px "IBM Plex Mono",monospace;color:var(--mute);font-style:normal}#perc .c i{color:var(--ko)}
#det{position:fixed;inset:auto 16px 16px auto;width:min(480px,calc(100vw - 32px));max-height:70vh;overflow:auto;background:#0e161c;border:1px solid var(--acc);border-radius:10px;padding:12px 14px;display:none;z-index:5;box-shadow:0 10px 40px #0009}
#det .x{position:absolute;top:6px;right:6px;min-height:30px;padding:3px 9px}#det p{margin:6px 0}.ctx{font:12px/1.5 "IBM Plex Mono",monospace;color:var(--mute)}
mark{background:#ffe58a33;color:#ffe58a;padding:0 2px}
#banner{margin-top:10px;background:#0e161cee;border:1px solid var(--acc);border-radius:8px;padding:10px 12px;display:none;font-size:13px}#banner b{color:var(--acc)}
.nota{font-size:11px;color:var(--mute);margin-top:6px}
@media (max-width:1100px){.rgrid{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}}
@media (max-width:900px){.grid,.low,.rgrid{grid-template-columns:minmax(0,1fr)}#feed{max-height:300px}.kpis{grid-template-columns:repeat(2,minmax(0,1fr))}.ctl{margin-left:0}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
.fxl{max-height:260px;overflow:auto;font-size:12.5px}.fx{display:grid;grid-template-columns:90px minmax(0,1.1fr) minmax(0,2fr);gap:8px;padding:5px 6px;border-bottom:1px solid #1c2a32;cursor:pointer}
.fx i{font-style:normal;font-family:IBM Plex Mono,monospace;color:#7d929c}.fx b{font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.fx.ok b,.fx.ok i{color:#6fdc8c}.fx.ko b,.fx.ko i{color:#ff7a70}.fx.nc b,.fx.nc i{color:#f2b84b}#modl .fx{grid-template-columns:90px minmax(0,1fr)}
</style></head><body>
<header>
 <h1><a id="indietro" href="#" hidden style="color:var(--mute);text-decoration:none;margin-right:10px" title="Torna alla vetrina">←</a><b>BISSO</b> · __TITOLO__</h1><div class="run" id="runlab">—</div>
 <script>(function(){var r=document.referrer||"";if(/index\.html|vetrina/.test(r)){var a=document.getElementById("indietro");a.hidden=false;a.href=r;}})();</script>
 <div class="ctl"><button id="bplay">❚❚ Pausa</button><button data-v="0.5">0,5×</button><button data-v="1" class="on">1×</button><button data-v="3">3×</button><button data-v="10">10×</button><button id="brst">↺ Dall'inizio</button><button id="bend">⇥ Vai alla fine</button><button id="bsnd" title="Suono: mattoni quando nascono i blocchi, scia quando si tracciano i collegamenti">♪ Suono spento</button><input id="vol" type="range" min="0" max="1" step="0.05" value="0.5" aria-label="Volume" style="width:80px;vertical-align:middle"></div>
</header>
<div class="grid">
 <section class="pan"><h2><span>BANCO DI LETTURA · documenti in scala reale (caratteri)</span><span id="clock" style="font-family:IBM Plex Mono,monospace">t = 0 µs</span></h2>
  <svg id="svg" viewBox="0 0 1000 120" role="img" aria-label="Documenti e citazioni trovate"></svg>
  <div class="kpis"><div><b id="k1">0</b><span>citazioni trovate</span></div><div><b id="k2">0</b><span>citazioni di rilievi respinte</span></div><div><b id="k3">0/0</b><span>rilievi verificati</span></div><div><b id="k4">0</b><span>vincoli critici · principale / altri documenti</span></div></div>
  <div id="banner"></div></section>
 <section class="pan"><h2><span>RILIEVI</span><span id="fcount">0</span></h2><div id="feed"></div></section>
</div>
<section class="pan rie"><h2><span>RIELABORA · stesse proposte, altro algoritmo o soglia, senza modello</span><span id="rstato">—</span></h2>
 <div class="rgrid">
  <div class="rctl"><label for="rliv">Livello di rigore</label>
   <select id="rliv"><option value="esatto">Identico · stringa esatta</option><option value="normalizzato">Normalizzato · tipografia e spazi</option><option value="sellers" selected>Tollerante · allineamento di Sellers</option><option value="jaccard">Parafrasi · Jaccard su 5-grammi</option></select>
   <label for="rsog">Soglia <b id="rsogv">0,92</b></label><input id="rsog" type="range" min="0.5" max="1" step="0.01" value="0.92">
   <label class="chk"><input type="checkbox" id="ranc" checked> Ancore: numeri e negazioni citati devono coincidere</label>
   <button id="brie" class="on">Rielabora</button>
   <p class="nota">Calcolo nel browser sui testi della traccia: nessun dato esce. Stesse formule del motore Python.</p></div>
  <div><div class="sub">Rilievi verificati al variare della soglia</div><svg id="rsens" viewBox="0 0 420 170" role="img" aria-label="Curva di sensibilità"></svg></div>
  <div><div class="sub">Distribuzione dei punteggi delle citazioni</div><svg id="rhist" viewBox="0 0 420 170" role="img" aria-label="Istogramma dei punteggi"></svg></div>
  <div><div class="sub">Cosa cambia rispetto all'esecuzione registrata</div><div id="rdiff"></div></div>
 </div></section>
<div class="low">
 <section class="pan"><h2><span>FONTI ESTERNE · norme, cataloghi, bibliografia</span><span id="fxn">—</span></h2><div id="fxl" class="fxl"></div></section>
<section class="pan"><h2><span>VERSIONI · frasi cambiate</span><span id="modn">—</span></h2><div id="modl" class="fxl"></div></section>
<section class="pan"><h2><span>TRACCIA · eventi reali, tocca una riga</span><span id="ecount">0/0</span></h2><div id="log"></div></section>
 <section class="pan" id="ptr"><h2><span>TRACCIABILITÀ · requisiti × documenti</span><span id="trn"></span></h2><div class="tr" id="tr"></div><p class="nota" id="trnota">Nessun requisito dichiarato nel caso.</p></section>
 <section class="pan"><h2><span>PERCORSO DI REVISIONE · prima i vincoli critici</span><span id="pn"></span></h2><div id="perc"><p class="nota">Si compone alla fine dell'esecuzione.</p></div></section>
</div>
<div id="det" role="dialog" aria-live="polite"><button class="x" id="dx" aria-label="Chiudi">✕</button><div id="dbody"></div></div>
<script>
/*__CONFRONTO__*/
{
const C=BISSO_CONFRONTO,BASE=/*__DATI__*/null,TIPI=/*__TIPI__*/null;
const COL={numerica:'#ff7b61',contraddizione:'#ffb547',statistica:'#ff5d9e',citazionale:'#c79bff',copertura:'#4fd1e0',rinvio:'#9fb0ba',clausola:'#e8d35a',implicita:'#6fdc8c',terminologica:'#9fb4ff'};
const DUR={avvio:300,documento:850,testo:0,cerca:330,rilievo:220,esito:380,assenza:230,conto:650,requisito:420,fonte:150,fine:900};
const NS='http://www.w3.org/2000/svg',$=s=>document.querySelector(s);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const svg=$('#svg');const X0=200,XW=780,BH=24,Y0=24,DY=56;
const NDOC=BASE.filter(e=>e.tipo==='documento').length;svg.setAttribute('viewBox',`0 0 1000 ${Y0+NDOC*DY}`);
let ev=BASE,i=0,speed=1,playing=true,timer=null,st,LAB='esecuzione registrata';
/* Suono: sintetizzato con Web Audio, nessun file. Mattone = colpo filtrato breve; scia = rumore che scorre
   con un filtro in salita e si sposta da sinistra a destra come la linea. Il timbro porta informazione:
   prova trovata (mattone chiaro, più acuto per i documenti in alto), prova mancante (tonfo sordo),
   rilievo critico (due note basse), fonte esterna difforme (nota calante). Spento finché non lo si accende. */
const SFX=(()=>{let ctx=null,on=false,master=null,rumore=null;
 const avvia=()=>{if(ctx)return;ctx=new (window.AudioContext||window.webkitAudioContext)();master=ctx.createGain();master.gain.value=+$('#vol').value;master.connect(ctx.destination);
  const n=ctx.sampleRate*1.5,b=ctx.createBuffer(1,n,ctx.sampleRate),d=b.getChannelData(0);for(let k=0;k<n;k++)d[k]=Math.random()*2-1;rumore=b};
 const pan=x=>{const p=ctx.createStereoPanner?ctx.createStereoPanner():null;if(p)p.pan.value=Math.max(-1,Math.min(1,(x-500)/500));return p};
 const catena=(nodi)=>{for(let k=0;k<nodi.length-1;k++)nodi[k].connect(nodi[k+1]);nodi[nodi.length-1].connect(master)};
 let ultimo=0;
 function mattone(acuto=.5,x=500,forza=1){if(!on||!ctx)return;const t=ctx.currentTime;if(t-ultimo<.035)return;ultimo=t;
  const src=ctx.createBufferSource();src.buffer=rumore;const bp=ctx.createBiquadFilter();bp.type='bandpass';bp.frequency.value=900+1600*acuto;bp.Q.value=3.5;
  const g=ctx.createGain();g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.55*forza,t+.004);g.gain.exponentialRampToValueAtTime(.001,t+.09);
  const o=ctx.createOscillator();o.type='triangle';o.frequency.setValueAtTime(170+120*acuto,t);o.frequency.exponentialRampToValueAtTime(70,t+.08);
  const go=ctx.createGain();go.gain.setValueAtTime(.35*forza,t);go.gain.exponentialRampToValueAtTime(.001,t+.1);
  const p=pan(x);catena(p?[src,bp,g,p]:[src,bp,g]);catena(p?[o,go,p]:[o,go]);src.start(t,Math.random());src.stop(t+.12);o.start(t);o.stop(t+.12)}
 function tonfo(x=500){if(!on||!ctx)return;const t=ctx.currentTime,o=ctx.createOscillator(),g=ctx.createGain();o.type='sine';o.frequency.setValueAtTime(95,t);o.frequency.exponentialRampToValueAtTime(45,t+.18);
  g.gain.setValueAtTime(.5,t);g.gain.exponentialRampToValueAtTime(.001,t+.22);const p=pan(x);catena(p?[o,g,p]:[o,g]);o.start(t);o.stop(t+.24)}
 function scia(ms,x1=300,x2=900){if(!on||!ctx)return;const t=ctx.currentTime,d=Math.max(.15,ms/1000);
  const src=ctx.createBufferSource();src.buffer=rumore;src.loop=true;const bp=ctx.createBiquadFilter();bp.type='bandpass';bp.Q.value=6;
  bp.frequency.setValueAtTime(350,t);bp.frequency.exponentialRampToValueAtTime(2600,t+d);
  const g=ctx.createGain();g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(.32,t+d*.25);g.gain.exponentialRampToValueAtTime(.001,t+d*1.15);
  const p=ctx.createStereoPanner?ctx.createStereoPanner():null;
  if(p){p.pan.setValueAtTime((x1-500)/500,t);p.pan.linearRampToValueAtTime(Math.max(-1,Math.min(1,(x2-500)/500)),t+d);catena([src,bp,g,p])}else catena([src,bp,g]);
  src.start(t);src.stop(t+d*1.2)}
 function nota(f1,f2,dur=.25,vol=.25){if(!on||!ctx)return;const t=ctx.currentTime,o=ctx.createOscillator(),g=ctx.createGain();o.type='sine';o.frequency.setValueAtTime(f1,t);o.frequency.linearRampToValueAtTime(f2,t+dur);
  g.gain.setValueAtTime(vol,t);g.gain.exponentialRampToValueAtTime(.001,t+dur+.05);catena([o,g]);o.start(t);o.stop(t+dur+.06)}
 const critico=()=>{nota(110,110,.18,.35);setTimeout(()=>nota(82,82,.3,.35),190)};
 $('#bsnd').onclick=()=>{avvia();on=!on;if(ctx.state==='suspended')ctx.resume();$('#bsnd').textContent=on?'♪ Suono acceso':'♪ Suono spento';$('#bsnd').classList.toggle('on',on);
  try{localStorage.setItem('bisso-suono',on?'1':'0')}catch(_){};if(on)mattone(.6)};
 $('#vol').oninput=()=>{if(master)master.gain.value=+$('#vol').value};
 return {mattone,tonfo,scia,nota,critico}})();

function reset(){clearTimeout(timer);i=0;['#fxl','#modl'].forEach(q=>{const x=$(q);if(x)x.innerHTML=''});st={docs:{},hits:{},rid:{},found:0,miss:0,ver:0,tot:0,crit:0,req:{},reqd:[],esiti:{}};
 svg.innerHTML=`<defs><linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="#4fd1e0" stop-opacity="0"/><stop offset="1" stop-color="#4fd1e0" stop-opacity=".9"/></linearGradient></defs><g id="gb"></g><g id="ga"></g><g id="gh"></g><g id="gs"></g>`;
 ['#feed','#log','#tr'].forEach(s=>$(s).innerHTML='');$('#perc').innerHTML='<p class="nota">Si compone alla fine dell\'esecuzione.</p>';
 $('#banner').style.display='none';$('#det').style.display='none';$('#runlab').innerHTML=LAB;kp()}
function kp(){$('#k1').textContent=st.found;$('#k2').textContent=st.miss;$('#k3').textContent=st.ver+'/'+st.tot;$('#k4').textContent=st.crit+' / '+(st.critA||0);$('#fcount').textContent=st.tot;$('#ecount').textContent=i+'/'+ev.length}
function el(t,a,p){const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);(p||svg).appendChild(e);return e}
function tween(ms,f,done){if(ms<=0){f(1);done&&done();return}const s=performance.now();const r=n=>{const k=Math.max(0,Math.min(1,(n-s)/ms));f(k);k<1?requestAnimationFrame(r):done&&done()};requestAnimationFrame(r)}
function xOf(d,off){return X0+(off/st.docs[d].caratteri)*XW}
function log(txt,cls,e){const d=document.createElement('div');d.className=cls||'';d.textContent=txt;if(e)d.onclick=()=>show(e);$('#log').appendChild(d);$('#log').scrollTop=1e9}
const T=e=>e.t_us!=null?(e.t_us/1000).toFixed(1).padStart(7)+' ms':'      — ';
const colR=r=>{const R=st.rid[r];return R?COL[R.tipo_r]||'#4fd1e0':(String(r).startsWith('REQ:')?'#4fd1e0':'#8aa4b0')};
function show(e){let h='';
 if(e.tipo==='cerca'){const D=st.docs[e.doc]||{};
  h=`<p style="font-family:IBM Plex Mono,monospace;color:${e.trovata?'var(--ok)':'var(--ko)'}">${e.trovata?(e.punteggio<1?'≈ accettata con tolleranza '+e.punteggio.toFixed(3):'✓ trovata'):'✗ non trovata'+(e.punteggio?' · punteggio '+e.punteggio.toFixed(3):'')+(e.ancora===false?' · ancora numerica violata':'')} · ${esc(e.rif)} · ${esc(D.titolo||e.doc)}${e.pagina&&D.pagine>1?' · p. '+e.pagina:''}</p><p>«${esc(e.testo)}»</p>`;
  if(e.trovata){const c=e.contesto,q=C.normalizza(e.testo),k=c.indexOf(q);h+=`<p class="ctx">${k<0?esc(c):esc(c.slice(0,k))+'<mark>'+esc(c.slice(k,k+q.length))+'</mark>'+esc(c.slice(k+q.length))}</p><p class="ctx">posizione ${e.off} di ${D.caratteri} · ${esc(e.algoritmo||'')} · ${e.us} µs reali</p>`}
  else h+=`<p class="ctx">passaggio più simile: «${esc(e.quasi)}»</p>`}
 else if(e.tipo==='rilievo'){h=`<p style="font-family:IBM Plex Mono,monospace">${esc(e.id)} · ${esc((TIPI[e.tipo_r]||{}).e||e.tipo_r)} · ${esc(e.gravita)} · ${esc(e.origine)}</p><p><b>${esc(e.titolo)}</b></p><p>${esc(e.spiegazione)}</p>${e.nota?'<p class="ctx">'+esc(e.nota)+'</p>':''}`}
 else if(e.tipo==='documento'){h=`<p><b>${esc(e.titolo)}</b></p><p class="ctx">${esc(e.file)} · ${e.pagine} pag. · ${e.caratteri} caratteri<br>sha256 ${esc(e.sha256)}… · estrazione ${(e.us/1000).toFixed(1)} ms</p>`}
 else h=`<pre class="ctx">${esc(JSON.stringify(e,null,1)).slice(0,3000)}</pre>`;
 $('#dbody').innerHTML=h;$('#det').style.display='block'}
$('#dx').onclick=()=>$('#det').style.display='none';
const H={
 avvio(e){log(`${T(e)}  avvio · livello ${e.livello}${e.soglia!=null?' ≥ '+e.soglia:''} · ancore ${e.ancore?'sì':'no'}`,'hd',e);return DUR.avvio},
 documento(e,f){const n=Object.keys(st.docs).length,y=Y0+n*DY;st.docs[e.id]={...e,y};const g=el('g',{},$('#gb'));
  el('text',{x:4,y:y+10,fill:'#d9e4e8','font-size':13,'font-weight':600},g).textContent=e.id;
  el('text',{x:4,y:y+26,fill:'#7d929c','font-size':11,'font-family':'IBM Plex Mono,monospace'},g).textContent=(e.caratteri/1000).toFixed(1)+'k car · '+e.pagine+' p.';
  el('rect',{x:X0,y,width:XW,height:BH,fill:'#121d24',rx:3},g);const fill=el('rect',{x:X0,y,width:0,height:BH,fill:'#1a2a33',rx:3},g);
  (e.confini||[]).forEach(c=>el('line',{x1:X0+c/e.caratteri*XW,x2:X0+c/e.caratteri*XW,y1:y,y2:y+BH,stroke:'#2a3b45'},g));
  const t=el('text',{x:X0+6,y:y+16,fill:'#7d929c','font-size':11},g);t.textContent=e.titolo.slice(0,90);
  if(!f)SFX.mattone(1-n/Math.max(1,NDOC),X0,1.2);
  tween(f?0:DUR.documento/speed*.8,k=>fill.setAttribute('width',XW*k));
  log(`${T(e)}  legge ${e.id} · ${e.pagine} p. · ${e.caratteri} car. · sha ${String(e.sha256).slice(0,8)}`,'',e);return DUR.documento},
 testo(){return 0},
 rilievo(e){st.rid[e.id]=e;st.tot++;
  document.querySelectorAll('.card').forEach(c=>c.style.boxShadow='');
  const c=document.createElement('div');c.className='card';c.id='c-'+e.id;c.style.setProperty('--c',COL[e.tipo_r]||'#4fd1e0');c.style.boxShadow='0 0 0 1px '+(COL[e.tipo_r]||'#4fd1e0')+' inset';
  c.innerHTML=`<div class="h"><span>${esc(e.id)}</span><span>${esc((TIPI[e.tipo_r]||{}).e||e.tipo_r)}</span><span>${esc(e.gravita)}</span><span class="st">…</span></div><div class="t">${esc(e.titolo)}</div>`;
  c.onclick=()=>show(e);$('#feed').prepend(c);kp();log(`${T(e)}  rilievo ${e.id} [${e.origine}] ${e.titolo}`,'hd',e);return DUR.rilievo},
 cerca(e,f){const D=st.docs[e.doc];if(!D){log(`${T(e)}  cerca ${e.doc}: documento assente`,'ko',e);return 50}
  const y=D.y,c=colR(e.rif),to=e.trovata?xOf(e.doc,e.off):X0+XW,req=/^(REQ|ERRATA|MEDIA):/.test(String(e.rif));if(e.trovata)st.found++;else if(!req)st.miss++;kp();
  const beam=el('rect',{x:X0,y:y-3,width:2,height:BH+6,fill:'url(#beam)'},$('#gs'));
  const fin=()=>{beam.remove();
   if(!f&&!req){e.trovata?SFX.mattone(1-(y-Y0)/Math.max(1,NDOC*DY),to,.7):SFX.tonfo(X0+XW/2)}
   if(e.trovata){const w=Math.max(2.5,e.lun/D.caratteri*XW),tol=e.punteggio!=null&&e.punteggio<1;const m=el('rect',{x:to,y:y-4,width:w,height:BH+8,fill:tol?'none':c,stroke:c,'stroke-width':tol?2:0,'stroke-dasharray':tol?'3 2':'',rx:1,opacity:.95,style:'cursor:pointer'},$('#gh'));m.onclick=()=>show(e);(st.hits[e.rif]=st.hits[e.rif]||[]).push({x:to+w/2,y,doc:e.doc})}
   else{const fl=el('rect',{x:X0,y,width:XW,height:BH,fill:'#ff5d52',opacity:.55},$('#gs'));tween(f?0:700/speed,k=>fl.setAttribute('opacity',.55*(1-k)),()=>fl.remove())}};
  tween(f?0:DUR.cerca/speed*.75,k=>{beam.setAttribute('x',X0+(to-X0)*k-40);beam.setAttribute('width',40)},fin);
  log(`${T(e)}  cerca ${String(e.rif).padEnd(5)} ${e.doc.padEnd(5)} ${e.trovata?'✓ @'+e.off:'✗'}${e.punteggio!=null&&e.punteggio<1?' '+e.punteggio.toFixed(3):''}${e.ancora===false?' ancora✗':''}  «${e.testo.slice(0,46)}${e.testo.length>46?'…':''}»  ${e.us} µs`,e.trovata?'':'ko',e);
  return req?140:DUR.cerca},
 assenza(e){const D=st.docs[e.doc];if(D){const t=el('text',{x:X0+XW/2,y:D.y+16,fill:e.confermata?'#c79bff':'#ff5d52','text-anchor':'middle','font-size':12,'font-family':'IBM Plex Mono,monospace'},$('#gs'));t.textContent=(e.confermata?'∅ «':'! «')+e.termine.slice(0,40)+'» '+(e.confermata?'non c\'è':'c\'è');tween(1100/speed,k=>t.setAttribute('opacity',1-k*k),()=>t.remove())}
  log(`${T(e)}  assenza ${e.rif} ${e.doc} «${e.termine}» ${e.confermata?'confermata':'NON confermata'}`,e.confermata?'':'ko',e);return DUR.assenza},
 esito(e,f){const c=$('#c-'+e.id);if(e.verificato)st.ver++;if(e.critico)st.crit++;if(e.critico_altrove)st.critA=(st.critA||0)+1;st.esiti[e.id]=e;kp();
  if(c){const s=c.querySelector('.st');s.className='st '+(e.verificato?'ok':e.fonte==='esterna'?'ex':'ko');s.innerHTML=(e.critico?'<span class="crit">critico</span> ':e.critico_altrove?'<span class="crit" style="opacity:.7">critico nel fascicolo</span> ':'')+(e.verificato?'✓ verificato':e.fonte==='esterna'?'fonte esterna':'✗ respinto')+(e.minimo!=null&&e.minimo<1?' · '+Number(e.minimo).toFixed(3):'')}
  const hs=st.hits[e.id]||[];if(e.verificato)for(let k=1;k<hs.length;k++){const a=hs[k-1],b=hs[k];if(a.doc===b.doc)continue;const mx=Math.min(985,Math.max(a.x,b.x)+60+Math.abs(a.y-b.y)*.25);
   const p=el('path',{d:`M${a.x} ${a.y+BH/2} Q${mx} ${(a.y+b.y)/2+BH/2} ${b.x} ${b.y+BH/2}`,fill:'none',stroke:colR(e.id),'stroke-width':1.6,opacity:.85},$('#ga'));const L=p.getTotalLength();p.style.strokeDasharray=L;p.style.strokeDashoffset=L;if(!f)SFX.scia(600/speed,a.x,b.x);tween(f?0:600/speed,q=>p.style.strokeDashoffset=L*(1-q))}
  if(!f&&(e.critico))SFX.critico();
  log(`${T(e)}  esito ${e.id} ${e.verificato?'✓ verificato':e.fonte==='esterna'?'fonte esterna':'✗ respinto'}${e.critico?' · CRITICO':''}`,e.verificato?'ok':'ko',e);return DUR.esito},
 conto(e){log(`${T(e)}  somma ${e.id} ${e.titolo}: ${e.calcolato.toLocaleString('it-IT')} vs ${e.dichiarato.toLocaleString('it-IT')} · ${e.esito}`,e.esito==='torna'?'ok':'ko',e);return DUR.conto},
 fonte(e){log(`${T(e)}  fonte ${e.fonte}${e.voce?' «'+e.voce+'»':''} ${e.cache?'(cache '+(e.consultata||'')+(e.via?', '+e.via:'')+')':''} → ${e.stato}`,'',e);return e.cache?20:DUR.fonte},
 consultazione(e,f){if(!f&&e.stato==='difforme')SFX.nota(660,440,.22,.18);st.fx=st.fx||{conforme:0,difforme:0,'non consultata':0};st.fx[e.stato]=(st.fx[e.stato]||0)+1;
  const d=document.createElement('div');d.className='fx '+(e.stato==='conforme'?'ok':e.stato==='difforme'?'ko':'nc');
  d.innerHTML=`<i>${esc(e.fonte)}</i><b>${esc(e.identificativo)}</b><span>${esc(e.esito)}</span>`;d.onclick=()=>show(e);$('#fxl').prepend(d);
  $('#fxn').textContent=`${st.fx.conforme} conformi · ${st.fx.difforme} difformi · ${st.fx['non consultata']} non consultati`;
  const D=st.docs[e.doc];if(D&&!f){const r=el('rect',{x:X0+XW+4,y:D.y,width:8,height:BH,fill:e.stato==='difforme'?'#ff5d52':e.stato==='conforme'?'#6fdc8c':'#f2b84b',rx:2},$('#gs'));tween(900/speed,k=>r.setAttribute('opacity',1-k),()=>r.remove())}
  log(`${T(e)}  ⇄ ${e.fonte} ${e.identificativo} → ${e.stato}: ${String(e.esito).slice(0,90)}`,e.stato==='difforme'?'ko':e.stato==='conforme'?'ok':'',e);return e.stato==='conforme'?60:220},
 controprova_doc(e){log(`${T(e)}  controprova ${e.doc}: seconda lettura con ${e.estrattore} · ${e.pagine} p. · impronta ${e.impronta_uguale?'uguale':'CAMBIATA'}`,e.impronta_uguale?'':'ko',e);return 120},
 controprova(e,f){const ok=e.esito==='confermata'||e.esito==='confermata con tolleranza';const c=$('#c-'+e.rif);
  if(c&&!ok){const s=c.querySelector('.st');if(s&&!s.dataset.fr){s.dataset.fr=1;s.innerHTML+=' · <span style="color:#f2b84b">prova fragile</span>'}}
  if(!f&&ok){const D=st.docs[e.doc];SFX.mattone(.9,D?X0+XW:800,.35)}
  log(`${T(e)}  controprova ${e.rif} ${e.genere} ${e.doc} → ${e.esito}${e.punteggio!=null&&e.punteggio<1?' '+e.punteggio:''}  «${String(e.testo).slice(0,50)}»`,ok?'ok':'ko',e);return ok?35:200},
 controprova_fine(e){log(`${T(e)}  controprova conclusa: ${e.confermate}/${e.citazioni} citazioni confermate alla lettera, ${e.con_tolleranza} con tolleranza, ${e.non_ritrovate} non ritrovate; assenze ${e.assenze_confermate}/${e.assenze}; file cambiati ${e.file_cambiati.length}`,e.non_ritrovate||e.file_cambiati.length?'ko':'ok',e);st.cp=e;return 500},
 esterna(e){log(`${T(e)}  prova esterna ${e.rif}: ${e.fonte} ${e.identificativo} · ${e.esito} · ${e.consultata||''}`,e.conferma?'ok':'ko',e);return 120},
 modifica(e){st.mod=(st.mod||0)+1;$('#modn').textContent=st.mod+' frasi cambiate tra '+e.da+' e '+e.a;
  const d=document.createElement('div');d.className='fx '+(e.cambio==='aggiunta'?'ok':e.cambio==='tolta'?'ko':'nc');d.innerHTML=`<i>${esc(e.cambio)}</i><span>${esc((e.dopo||e.prima).slice(0,160))}</span>`;d.onclick=()=>show(e);$('#modl').appendChild(d);return 40},
 media(e){log(`${T(e)}  media ${e.id} ${e.titolo}: ${e.complessiva} da ${e.parti.join(' · ')} → ${e.esito}`,String(e.esito).includes('NON')?'ko':'ok',e);return 180},
 errata(e){log(`${T(e)}  errata ${e.id} (${e.doc}) ${e.titolo}: ${e.applicata?'applicata':'NON applicata'}`,e.applicata?'ok':'ko',e);return 160},
 requisito(e){if(!st.req[e.id]){st.req[e.id]={titolo:e.titolo,celle:{}}}if(!st.reqd.includes(e.doc))st.reqd.push(e.doc);st.req[e.id].celle[e.doc]=e.stato;disegnaTr();
  log(`${T(e)}  requisito ${e.id} in ${e.doc}: ${e.stato}`,e.stato==='coperto'?'ok':'ko',e);return DUR.requisito},
 fine(e){const P=(e.percorso||[]);$('#perc').innerHTML=P.length?P.map((id,k)=>{const R=st.rid[id]||{},E=st.esiti[id]||{};return `<div class="${E.critico?'c':''}" data-id="${esc(id)}"><i>${k+1}</i><span><b>${esc(id)}</b> ${esc(R.titolo||'')}${E.critico?' <span class="crit">critico</span>':''}</span></div>`}).join(''):'<p class="nota">Nessun rilievo verificato.</p>';
  $('#pn').textContent=P.length;document.querySelectorAll('#perc [data-id]').forEach(d=>d.onclick=()=>{const R=st.rid[d.dataset.id];R&&show(R)});
  const R1=P.length?st.rid[P[0]]:null;banner(`<b>${e.verificati} rilievi verificati · vincoli critici: ${e.critici} nel documento principale, ${e.critici_altrove||0} negli altri documenti del fascicolo.</b>${st.cp?` Controprova sugli originali: ${st.cp.confermate+st.cp.con_tolleranza}/${st.cp.citazioni} citazioni ritrovate, ${st.cp.non_ritrovate} da guardare.`:''} ${R1?'Primo da affrontare: '+esc(P[0])+' — '+esc(R1.titolo)+'.':''} ${e.respinti&&e.respinti.length?'Respinti perché le prove non esistono nel testo: '+esc(e.respinti.join(', '))+'.':''}`);
  log(`${T(e)}  fine · ${e.verificati} verificati · ${e.critici} critici`,'hd',e);return DUR.fine}
};
function disegnaTr(){const ids=Object.keys(st.req);if(!ids.length)return;$('#trnota').textContent='coperto = formulazione trovata · non trovato = da leggere · contraddetto = un rilievo verificato lo smentisce';
 const tr=$('#tr');tr.style.gridTemplateColumns=`minmax(0,1.6fr) repeat(${st.reqd.length},minmax(0,1fr))`;
 tr.innerHTML='<span class="h"></span>'+st.reqd.map(d=>`<span class="h" style="text-align:center">${esc(d)}</span>`).join('')+ids.map(id=>`<span class="h">${esc(id)} ${esc(st.req[id].titolo)}</span>`+st.reqd.map(d=>{const s=st.req[id].celle[d];return `<span class="${s==='coperto'?'cop':s==='contraddetto'?'con':s?'nt':''}">${s?esc(s):'·'}</span>`}).join('')).join('');
 $('#trn').textContent=ids.length+' × '+st.reqd.length}
function banner(h){const b=$('#banner');b.innerHTML=h;b.style.display='block'}
// ------------------------------------------------------------------ RIELABORA
const TXT={},ORI={};BASE.forEach(e=>{if(e.tipo==='testo'){TXT[e.id]=e.pagine;ORI[e.id]=e.originali||e.pagine}});
const CIT=[],seen=new Set();BASE.forEach(e=>{if(e.tipo==='cerca'){const k=e.doc+'\u0001'+e.testo;if(!seen.has(k)){seen.add(k);CIT.push({doc:e.doc,testo:e.testo})}}});
const CACHE={},NOMI={esatto:'identico',normalizzato:'normalizzato',sellers:'tollerante (Sellers)',jaccard:'parafrasi (Jaccard)'},PRE={esatto:1,normalizzato:1,sellers:.92,jaccard:.55};
function punteggio(alg,doc,q){const P=TXT[doc];if(!P)return{p:0,anc:true,off:null,pag:null,us:0};const t0=performance.now();let best={p:-1,anc:true},base=0;const qn=C.normalizza(q);
 for(let i=0;i<P.length;i++){const t=P[i];let r,anc=true;
  if(alg==='esatto'){const k=(ORI[doc][i]||'').indexOf(q);r={punteggio:k>=0?1:0,inizio:k>=0?Math.max(0,t.indexOf(qn)):null}}
  else{r=C.normalizzato(q,t);if(r.punteggio<1&&alg!=='normalizzato'){r=alg==='sellers'?C.sellers(q,t):C.jaccard(q,t);anc=C.ancora(qn,t,r.inizio,r.fine)}}
  if(r.punteggio>best.p)best={p:r.punteggio,anc,off:r.inizio!=null?base+r.inizio:null,pag:i+1};base+=t.length+1;if(best.p>=1)break}
 best.us=Math.round((performance.now()-t0)*1000);return best}
function calcola(alg,done){if(CACHE[alg])return done(CACHE[alg]);const out={};let k=0;
 const lotto=()=>{const t1=performance.now();while(k<CIT.length&&performance.now()-t1<40){const c=CIT[k++];out[c.doc+'\u0001'+c.testo]=punteggio(alg,c.doc,c.testo)}$('#rstato').textContent='calcolo '+k+'/'+CIT.length;if(k<CIT.length)setTimeout(lotto,0);else{CACHE[alg]=out;done(out)}};lotto()}
const passa=(x,sog,anc)=>x.p>=sog-1e-9&&(!anc||x.anc);
function esiti(sc,sog,anc){const R={},ord=[],REQ={};let cur=null;
 BASE.forEach(e=>{if(e.tipo==='rilievo'){cur={id:e.id,titolo:e.titolo,tipo:e.tipo_r,fonte:e.fonte,obb:e.obbligatorio!==false&&(e.certezza||'alta')==='alta',cit:[],ass:[]};R[e.id]=cur;ord.push(e.id)}
  else if(e.tipo==='cerca'&&cur&&e.rif===cur.id)cur.cit.push(e);else if(e.tipo==='assenza'&&cur&&e.rif===cur.id)cur.ass.push(e);else if(e.tipo==='esito'&&R[e.id])R[e.id].base=e.verificato;
  if(e.tipo==='cerca'&&String(e.rif).startsWith('REQ:')){const k=e.rif.slice(4)+'\u0001'+e.doc;REQ[k]=REQ[k]||passa(sc[e.doc+'\u0001'+e.testo],sog,anc)}});
 ord.forEach(id=>{const r=R[id];const ps=r.cit.map(c=>sc[c.doc+'\u0001'+c.testo]);r.min=ps.length?Math.min(...ps.map(x=>x.p)):null;
  r.ver=r.fonte!=='esterna'&&(ps.length+r.ass.length)>0&&ps.every(x=>passa(x,sog,anc))&&r.ass.every(a=>a.confermata);
  const m=/^RQ-(.+)-([^-]+)$/.exec(id);if(m&&REQ[m[1]+'\u0001'+m[2]])r.ver=false; // requisito ora coperto: rilievo superato
  r.crit=r.ver&&(TIPI[r.tipo]||{}).c&&r.obb});return{R,ord,REQ}}
function analisi(sc,alg,sog,anc){const {R,ord}=esiti(sc,sog,anc);const nd=ord.filter(id=>R[id].fonte!=='esterna').length||1;const W=420,H=170,L=34,B=24;
 const pts=[];for(let t=0.5;t<=1.0001;t+=0.01){const {R:Rt}=esiti(sc,t,anc);pts.push([t,ord.filter(id=>Rt[id].ver).length])}
 const X=t=>L+(t-0.5)/0.5*(W-L-10),Y=v=>H-B-(v/nd)*(H-B-12);let d='';pts.forEach(([t,v],k)=>{d+=(k?'H'+X(t).toFixed(1)+'V':'M'+X(t).toFixed(1)+' ')+Y(v).toFixed(1)});
 const cur=ord.filter(id=>R[id].ver).length;
 $('#rsens').innerHTML=`<line x1="${L}" x2="${W-10}" y1="${H-B}" y2="${H-B}" stroke="#2a3b45"/><line x1="${L}" x2="${L}" y1="12" y2="${H-B}" stroke="#2a3b45"/>${[0.5,0.6,0.7,0.8,0.9,1].map(t=>`<text x="${X(t)}" y="${H-8}" fill="#7d929c" font-size="10" text-anchor="middle">${t.toFixed(1).replace('.',',')}</text>`).join('')}<text x="${L-6}" y="${Y(nd)+4}" fill="#7d929c" font-size="10" text-anchor="end">${nd}</text><text x="${L-6}" y="${Y(0)}" fill="#7d929c" font-size="10" text-anchor="end">0</text><path d="${d}" fill="none" stroke="#4fd1e0" stroke-width="2"/><line x1="${X(sog)}" x2="${X(sog)}" y1="12" y2="${H-B}" stroke="#ffb547" stroke-dasharray="4 3"/><text x="${Math.min(X(sog)+5,W-70)}" y="24" fill="#ffb547" font-size="11">${cur}/${nd} a ${sog.toFixed(2).replace('.',',')}</text>`;
 const ps=Object.values(sc).map(x=>x.p),bins=Array(20).fill(0);ps.forEach(p=>bins[Math.min(19,Math.floor(p*20))]++);const mx=Math.max(1,...bins),bw=(W-L-10)/20;
 $('#rhist').innerHTML=bins.map((b,k)=>`<rect x="${L+k*bw}" y="${H-B-(b/mx)*(H-B-12)}" width="${bw-2}" height="${(b/mx)*(H-B-12)}" fill="${(k+1)/20<=sog-1e-9?'#ff5d52':'#4fd1e0'}" opacity=".85"><title>${(k/20).toFixed(2)}–${((k+1)/20).toFixed(2)}: ${b}</title></rect>`).join('')+`<line x1="${L}" x2="${W-10}" y1="${H-B}" y2="${H-B}" stroke="#2a3b45"/>${[0,.25,.5,.75,1].map(t=>`<text x="${L+t*(W-L-10)}" y="${H-8}" fill="#7d929c" font-size="10" text-anchor="middle">${String(t).replace('.',',')}</text>`).join('')}<line x1="${L+sog*(W-L-10)}" x2="${L+sog*(W-L-10)}" y1="12" y2="${H-B}" stroke="#ffb547" stroke-dasharray="4 3"/><text x="${L+4}" y="20" fill="#7d929c" font-size="10">${ps.length} citazioni · ${ps.filter(p=>p>=1).length} identiche dopo normalizzazione</text>`;
 const ch=ord.filter(id=>R[id].fonte!=='esterna'&&R[id].ver!==R[id].base);
 $('#rdiff').innerHTML=(ch.length?ch.map(id=>`<div><b>${esc(id)}</b> ${R[id].base?'verificato → respinto':'respinto → verificato'}${R[id].min!=null?' · minimo '+R[id].min.toFixed(3):''}<br>${esc(R[id].titolo)}</div>`).join(''):`<div>Nessun rilievo cambia esito con ${esc(NOMI[alg])} ≥ ${sog.toFixed(2).replace('.',',')}${anc?'':' senza ancore'}.</div>`)+`<div>Verificati con tolleranza (punteggio sotto 1): ${ord.filter(id=>R[id].ver&&R[id].min!=null&&R[id].min<1).map(id=>esc(id)+' '+R[id].min.toFixed(3)).join(', ')||'nessuno'}</div>`;
 $('#rstato').textContent=NOMI[alg]+' ≥ '+sog.toFixed(2).replace('.',',')+(anc?' · ancore':'');return {R}}
function aggiorna(){const alg=$('#rliv').value,sog=+$('#rsog').value,anc=$('#ranc').checked;$('#rsogv').textContent=sog.toFixed(2).replace('.',',');calcola(alg,sc=>analisi(sc,alg,sog,anc))}
$('#rliv').onchange=()=>{$('#rsog').value=PRE[$('#rliv').value];aggiorna()};$('#rsog').oninput=aggiorna;$('#ranc').onchange=aggiorna;
let NR=0;
$('#brie').onclick=()=>{const alg=$('#rliv').value,sog=+$('#rsog').value,anc=$('#ranc').checked;calcola(alg,sc=>{analisi(sc,alg,sog,anc);const {R,ord,REQ}=esiti(sc,sog,anc);NR++;let t=0;
 const nuovo=BASE.map(e=>{if(e.tipo==='cerca'){const r=sc[e.doc+'\u0001'+e.testo];t+=r.us;const ok=passa(r,sog,anc);return {...e,t_us:t,trovata:ok,off:ok?r.off:null,pagina:r.pag,punteggio:r.p,ancora:r.anc,algoritmo:NOMI[alg],us:r.us,contesto:ok&&r.off!=null?ctx(e.doc,r.off,e.testo.length):e.contesto,quasi:ok?'':(r.off!=null?ctx(e.doc,r.off,e.testo.length):'')}}
  if(e.tipo==='esito'&&R[e.id])return {...e,t_us:t,verificato:R[e.id].ver,critico:R[e.id].crit,minimo:R[e.id].min};
  if(e.tipo==='requisito'){const cov=REQ[e.id+'\u0001'+e.doc];return {...e,t_us:t,stato:e.stato==='contraddetto'?e.stato:(cov?'coperto':'non trovato')}}
  if(e.tipo==='fine'){const v=ord.filter(id=>R[id].ver);const pr=v.slice().sort((a,b)=>(R[b].crit-R[a].crit));return {...e,t_us:t,verificati:v.length,critici:v.filter(id=>R[id].crit).length,respinti:ord.filter(id=>R[id].fonte!=='esterna'&&!R[id].ver&&R[id].cit.length),percorso:pr}}
  if(e.tipo==='avvio')return {...e,t_us:0,livello:NOMI[alg],soglia:sog,ancore:anc};return {...e,t_us:e.t_us!=null?t:null}});
 ev=nuovo;LAB='rielaborazione <b>'+NR+'</b> · '+esc(NOMI[alg])+' ≥ '+sog.toFixed(2).replace('.',',')+(anc?' · ancore':'');reset();playing=true;$('#bplay').textContent='❚❚ Pausa';window.scrollTo({top:0,behavior:'smooth'});step()})};
function ctx(doc,off,len){const all=TXT[doc].join(' '),a=Math.max(0,off-90),b=Math.min(all.length,off+len+90);return (a?'…':'')+all.slice(a,b)+(b<all.length?'…':'')}
// ------------------------------------------------------------------ riproduzione
function step(){if(!playing)return;if(i>=ev.length){$('#bplay').textContent='▶ Riproduci';playing=false;return}
 const e=ev[i++];if(e.t_us!=null)$('#clock').textContent='t = '+Math.round(e.t_us).toLocaleString('it-IT')+' µs';const d=(H[e.tipo]||(()=>40))(e,false);kp();timer=setTimeout(step,d/speed)}
function toEnd(){clearTimeout(timer);while(i<ev.length){const e=ev[i++];if(e.t_us!=null)$('#clock').textContent='t = '+Math.round(e.t_us).toLocaleString('it-IT')+' µs';(H[e.tipo]||(()=>0))(e,true)}kp();playing=false;$('#bplay').textContent='▶ Riproduci'}
$('#bplay').onclick=()=>{if(i>=ev.length){reset();playing=true}else playing=!playing;$('#bplay').textContent=playing?'❚❚ Pausa':'▶ Riprendi';if(playing)step()};
$('#brst').onclick=()=>{reset();playing=true;$('#bplay').textContent='❚❚ Pausa';step()};$('#bend').onclick=toEnd;
document.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>{speed=+b.dataset.v;document.querySelectorAll('[data-v]').forEach(x=>x.classList.toggle('on',x===b))});
reset();aggiorna();if(matchMedia('(prefers-reduced-motion: reduce)').matches)toEnd();else setTimeout(step,500);
}
</script></body></html>"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Genera la regia animata da una traccia JSONL")
    ap.add_argument("traccia")
    ap.add_argument("--out", default="regia.html")
    ap.add_argument("--titolo", default="")
    a = ap.parse_args(argv)
    ev = [json.loads(l) for l in Path(a.traccia).read_text(encoding="utf-8").splitlines() if l.strip()]
    print(genera(ev, Path(a.out), a.titolo))


if __name__ == "__main__":
    main()
