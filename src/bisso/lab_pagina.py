"""Interfaccia del laboratorio: inserimento, modalità di analisi e uscita dinamica (una sola pagina, senza dipendenze)."""

PAGINA = r"""<!DOCTYPE html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>BISSO · laboratorio</title><style>
:root{--bg:#070c10;--pan:#0e161c;--pan2:#0b1217;--line:#1c2a32;--ink:#d9e4e8;--mute:#7d929c;--acc:#4fd1e0;--ok:#6fdc8c;--ko:#ff6b60;--warn:#ffb547;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:13.5px/1.45 "IBM Plex Sans",system-ui,sans-serif;height:100vh;display:grid;grid-template-columns:1fr;grid-template-rows:auto 1fr}
.vista{display:none;grid-template-columns:300px 1fr;min-height:0;overflow:hidden}.vista.on{display:grid}
nav{display:flex;gap:4px;align-items:center}nav button,.dom button{width:auto;margin:0;padding:6px 11px;background:#111c23;color:var(--mute);font:600 12px var(--mono);border:1px solid var(--line)}
nav button.on,.dom button.on{background:var(--acc);color:#04141a;border-color:var(--acc)}.dom{display:flex;border-radius:7px;overflow:hidden}.dom button{border-radius:0}.dom button:disabled{opacity:.45;cursor:not-allowed}
nav a{color:var(--acc);font:600 12px var(--mono);margin-left:8px;text-decoration:none}
.chip{display:inline-block;border:1px solid var(--acc);border-radius:12px;padding:2px 9px;margin:2px 4px 2px 0;font:11.5px var(--mono);cursor:pointer}.chip:hover{background:#2a1a1a}
.cfbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.cfbar select{width:auto}.cfbar button{width:auto;margin:0;padding:5px 10px}
.estr{font-size:12px;border-left:3px solid var(--line);padding:3px 8px;margin:5px 0;cursor:pointer;color:#b8c7cd}.estr:hover{border-color:var(--acc)}.estr b{font:11px var(--mono);color:var(--acc)}
table.ed{width:100%;border-collapse:collapse;font-size:12.5px}table.ed td,table.ed th{border-bottom:1px solid var(--line);padding:3px 4px;vertical-align:middle;text-align:left}table.ed th{font:600 10.5px var(--mono);color:var(--mute);text-transform:uppercase}
table.ed input{padding:4px 6px;font-size:12px}table.ed td.mini button{width:22px;padding:2px;margin:0 1px;font-size:11px;background:#16242c;color:var(--ink)}
.cop{height:8px;background:#15232b;border-radius:4px;position:relative;width:90px;display:inline-block;vertical-align:middle}.cop i{position:absolute;inset:0 auto 0 0;border-radius:4px}
.lib h3{font:600 10.5px var(--mono);color:var(--mute);text-transform:uppercase;margin:12px 0 4px}.lib div{padding:5px 7px;border-radius:6px;cursor:pointer;font-size:12.5px}.lib div:hover,.lib div.on{background:#13232b}.lib small{color:var(--mute);font:10.5px var(--mono)}
.badge{font:10px var(--mono);border:1px solid var(--line);border-radius:4px;padding:0 4px;color:var(--mute);margin-left:4px}
textarea{width:100%;background:#0a1116;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:7px 8px;font:12.5px "IBM Plex Sans",system-ui;min-height:52px}
.campi{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px 10px}.campi .tutta{grid-column:1/-1}
.errori{color:var(--ko);font:12px var(--mono);margin-top:6px}.ok{color:var(--ok);font:12px var(--mono);margin-top:6px}
.kp{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:8px;margin:4px 0 10px}.kp div{border:1px solid var(--line);border-radius:8px;padding:7px 10px}.kp b{display:block;font:600 18px var(--mono);color:var(--warn)}.kp span{font-size:11.5px;color:var(--mute)}
#pop table{width:100%;border-collapse:collapse;font-size:12.5px}#pop td,#pop th{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}#pop th{font:600 10.5px var(--mono);color:var(--mute);text-transform:uppercase}
#albero text.foglia{cursor:pointer}#albero text.foglia:hover{text-decoration:underline}
#desmod{font-size:12px;color:var(--mute);margin-top:5px}#desmod a{color:var(--acc)}
header{padding:12px 18px;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:16px;justify-content:space-between}
h1{margin:0;font-size:17px}h1 b{color:var(--acc)}.sub{color:var(--mute);font:11.5px var(--mono)}
#stato{font:12px var(--mono);color:var(--acc)}#barra{height:3px;background:var(--line);position:relative;flex:1;max-width:420px;border-radius:2px;overflow:hidden}#barra i{position:absolute;inset:0 auto 0 0;width:0;background:var(--acc);transition:width .3s}
aside{border-right:1px solid var(--line);padding:14px 16px;overflow:auto;background:var(--pan2)}
aside h2,section h2{font:600 11px/1 var(--mono);letter-spacing:.09em;text-transform:uppercase;color:var(--mute);margin:14px 0 8px;display:flex;justify-content:space-between;gap:8px}
section h2 span{color:var(--acc);text-transform:none;letter-spacing:0}
label{display:block;font-size:12.5px;color:#b8c7cd;margin:7px 0 3px}input[type=text],input[type=number],select{width:100%;background:#0a1116;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:7px 8px;font:12.5px var(--mono)}
.riga{display:flex;gap:6px}.riga>*{flex:1}.spunta{display:flex;gap:7px;align-items:center;font-size:12.5px;margin:5px 0;color:#b8c7cd}.spunta input{accent-color:var(--acc)}
button{background:var(--acc);color:#04141a;border:0;border-radius:6px;padding:9px 12px;font:600 13px var(--mono);cursor:pointer;width:100%;margin-top:10px}button.sec{background:#1c2a32;color:var(--ink)}button:disabled{opacity:.4}
#sfoglia,.sf{font:11.5px var(--mono);max-height:150px;overflow:auto;border:1px solid var(--line);border-radius:6px;margin-top:4px;display:none}#sfoglia div,.sf div{padding:3px 7px;cursor:pointer}#sfoglia div:hover,.sf div:hover{background:#13232b}
main{overflow:auto;padding:12px 14px 40px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:12px;align-content:start}
section{background:var(--pan);border:1px solid var(--line);border-radius:10px;padding:10px 12px}section.lungo{grid-column:1/-1}
svg{display:block;width:100%;height:auto}svg text{font-family:var(--mono)}.nota{color:var(--mute);font-size:12px;margin:6px 0 0}
#log{height:190px;overflow:auto;font:11.5px/1.55 var(--mono);color:#a9bcc4}#log div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis;animation:entra .25s}#log b{color:var(--acc);font-weight:600}
@keyframes entra{from{opacity:0;transform:translateX(-5px)}}.spark{height:54px}.fine a{display:inline-block;margin:6px 8px 0 0;color:var(--acc);font:12.5px var(--mono)}
#selv{width:auto;display:inline-block;padding:3px 6px}#amp{width:110px;vertical-align:middle;accent-color:var(--acc)}
.tip{position:fixed;pointer-events:none;background:#0d1519;border:1px solid var(--acc);border-radius:6px;padding:5px 8px;font:11.5px var(--mono);display:none;z-index:9;max-width:380px}
.nodo{transition:opacity .5s}.sup{transition:fill .4s}
</style></head><body>
<header><div><h1><b>BISSO</b> · laboratorio dello scheletro e delle copie</h1><div class="sub">matrice e algoritmi locali · MP e ML con bootstrap · morfometria con landmark · BISSO __VER__</div></div>
<nav><div class="dom" title="Ambito dei documenti"><button class="on" data-d="pa">PA ed enti di ricerca</button><button data-d="scienza" disabled title="In arrivo: modelli e corpus per i progetti scientifici">Progetti scientifici</button></div>
<a href="/" title="Pagina d'avvio">BISSO</a><a href="/fascicolo" title="Verifica di un fascicolo">Fascicolo</a><button class="on" data-v="analisi">Corpus</button><button data-v="modelli">Modelli</button><a href="/guida" target="_blank">Guida</a></nav>
<div id="barra"><i></i></div><div id="stato">pronto</div></header>
<div class="vista on" id="v-analisi">
<aside>
<h2>Documenti</h2>
<label>Cartella</label><input type="text" id="cartella" placeholder="~/Downloads/piao"><div id="sfoglia"></div>
<div class="riga"><button class="sec" id="bsf" style="margin-top:6px">Sfoglia</button></div>
<label>Filtro sul nome dei file (vuoto = tutti)</label><input type="text" id="filtro" value="">
<label title="Un documento esterno al corpus (per esempio il principale di un fascicolo) da collocare nella popolazione: morfospazio, parenti nell'albero, testo in comune">Documento da collocare (facoltativo)</label>
<div class="riga"><input type="text" id="documento" placeholder="~/…/relazione.pdf"><button class="sec" id="bdoc" style="margin:0;flex:0 0 auto;width:auto;padding:7px 10px">…</button></div><div id="sfdoc" class="sf"></div>
<h2>Modello</h2>
<select id="modello"><option value="ANAC bando tipo">Bandi tipo ANAC (il più adatto fra 2017 e 2021)</option><option value="emerso">Nessuno: modello emerso dal corpus</option></select><div id="desmod"></div>
<label class="spunta"><input type="checkbox" id="esterni" checked>modelli ufficiali come taxa esterni (radice)</label>
<h2>Analisi</h2>
<label class="spunta"><input type="checkbox" id="morfometria" checked>morfometria con landmark (Procrustes, TPS, PCA)</label>
<label class="spunta"><input type="checkbox" id="mp" checked>massima parsimonia</label>
<label class="spunta"><input type="checkbox" id="ml" checked>massima verosimiglianza (Mkv)</label>
<label class="spunta"><input type="checkbox" id="rete" checked>median-joining network (vettori mediani)</label>
<label class="spunta"><input type="checkbox" id="ld" checked>linkage disequilibrium fra i blocchi</label>
<label class="spunta"><input type="checkbox" id="selezione" checked>selezione sulle clausole (dN/dS)</label>
<div class="riga"><div><label>ε del network</label><input type="number" id="eps" value="0" min="0" step="5"></div><div><label>Max mediani</label><input type="number" id="maxmed" value="300" min="10"></div></div>
<div class="riga"><div><label>Bootstrap</label><input type="number" id="bootstrap" value="200" min="0" step="50"></div><div><label>Partenze MP</label><input type="number" id="partenze" value="5" min="1"></div></div>
<div class="riga"><div><label>Seme</label><input type="number" id="seme" value="1"></div><div><label>Processi</label><input type="number" id="processi" placeholder="tutti"></div></div>
<h2>Caratteri</h2>
<label class="spunta"><input type="checkbox" class="fam" value="blocco" checked>blocchi di testo copiati</label>
<label class="spunta"><input type="checkbox" class="fam" value="sezione" checked>presenza delle sezioni</label>
<label class="spunta"><input type="checkbox" class="fam" value="ordine" checked>ordine delle sezioni</label>
<label class="spunta"><input type="checkbox" class="fam" value="difetto" checked>difetti di struttura</label>
<label class="spunta"><input type="checkbox" id="lento" checked>animazione di Procrustes rallentata</label>
<button id="avvia">Avvia l'analisi</button><button class="sec" id="ferma" disabled>Ferma</button>
<div class="fine" id="fine"></div>
</aside>
<main>
<section class="lungo" id="popsec" style="display:none;border-color:var(--warn)"><h2>Il documento nella sua popolazione <span id="popk"></span></h2><div id="pop"></div></section>
<section><h2>Scheletri <span id="nsk"></span></h2><svg id="sk" viewBox="0 0 600 40"></svg><p class="nota">Ogni riga è un documento appena letto: le sezioni lungo il testo, colorate per sezione del modello; grigio = sezione propria, rosso = difetto.</p></section>
<section><h2>Landmark e griglia <span id="lmk"></span></h2><svg id="lm" viewBox="0 0 640 460"></svg>
<div class="nota">Documento <select id="selv"><option value="">— consenso —</option></select> · amplificazione <input type="range" id="amp" min="1" max="4" step="0.5" value="1"> <span id="ampv">×1</span></div></section>
<section class="lungo"><h2>Confronto fra testi <span id="cfk"></span></h2>
<div class="cfbar"><span id="cfsel"></span><select id="cfadd"><option value="">+ documento…</option></select><button id="cfgo" class="sec">Confronta</button>
<span class="nota" style="margin:0">nastri: <b style="color:#4fd1e0">in sede</b> · <b style="color:#ffb547">spostato in un'altra sezione</b> · <b style="color:#8aa1aa">fuori dalle sezioni del modello</b></span></div>
<svg id="conf" viewBox="0 0 1100 120"></svg><div id="cfinfo" class="nota"></div><div id="cfestr"></div></section>
<section class="lungo" id="selsec" style="display:none"><h2>Selezione sulle clausole (dN/dS) <span id="selk"></span></h2>
<div class="riga" style="align-items:flex-start"><svg id="selsvg" viewBox="0 0 520 60" style="flex:1"></svg><div id="seltab" style="flex:1.4;max-height:440px;overflow:auto"></div></div>
<p class="nota">Come in genetica si separano le mutazioni che cambiano la proteina da quelle che non la cambiano, qui si separano le modifiche che cambiano un obbligo (soglie, termini, negazioni, «deve/può», «almeno/massimo») da quelle che cambiano solo le parole, e si contano soltanto nei punti che la famiglia tiene fermi (≥ 80% dei documenti con lo stesso valore). ω sotto 1: sezione copiata fedelmente; sopra 1: cambiano più gli obblighi delle parole. A destra i documenti con più obblighi cambiati rispetto all'atteso: è una lista di lettura, non un verdetto.</p></section>
<section class="lungo"><h2>Cladogramma <span id="clk"></span></h2>
<div class="riga"><svg class="spark" id="spmp" viewBox="0 0 300 54"></svg><svg class="spark" id="spml" viewBox="0 0 300 54"></svg><svg class="spark" id="spbs" viewBox="0 0 300 54"></svg></div>
<svg id="albero" viewBox="0 0 1100 80"></svg></section>
<section><h2>Median-joining network <span id="rtk"></span></h2><svg id="rete" viewBox="0 0 640 520"></svg>
<p class="nota">Nodi colorati = documenti (torta se più documenti identici), punti scuri = vettori mediani (antenati non osservati). La lunghezza dei collegamenti è proporzionale ai passi; passa sopra un collegamento per il numero di caratteri che cambiano.</p></section>
<section><h2>Linkage disequilibrium <span id="ldk"></span></h2><canvas id="ldc" width="520" height="520" style="width:100%;max-width:520px;display:block;margin:auto;image-rendering:pixelated"></canvas><svg id="ldd" viewBox="0 0 520 150"></svg>
<p class="nota">Matrice r² fra i blocchi copiati, nell'ordine in cui compaiono nel testo: i quadrati chiari lungo la diagonale sono blocchi che viaggiano insieme. Sotto: r² e quota di coppie incompatibili (test dei quattro gameti) contro la distanza nel testo.</p></section>
<section class="lungo"><h2>Foglie: codici e categorie <span id="otk"></span></h2><div id="otu" style="max-height:320px;overflow:auto"></div></section>
<section class="lungo"><h2>Console</h2><div id="log"></div></section>
</main></div>
<div class="vista" id="v-modelli">
<aside class="lib"><h2>Libreria dei modelli</h2><div id="lib"></div><button id="nuovo">Nuovo modello</button>
<p class="nota">I modelli distribuiti non si modificano: salvando, la copia va nella tua cartella <code id="cartut"></code> e prende il posto dell'originale con lo stesso id.</p></aside>
<main>
<section class="lungo"><h2>Modello <span id="edst"></span></h2><div class="campi">
<div class="tutta"><label>Nome (etichetta nei grafici e nome del gruppo esterno)</label><input type="text" id="m_nome"></div>
<div><label>Id (nome del file)</label><input type="text" id="m_id" placeholder="dal nome"></div>
<div><label>Categoria</label><select id="m_cat"></select></div>
<div><label>Famiglia (modelli che competono)</label><input type="text" id="m_fam" placeholder="es. ANAC bando tipo"></div>
<div><label>Riconoscimento dei titoli</label><select id="m_est"><option value="numerata">numerati («12. TITOLO»)</option><option value="forma">dalla forma (PIAO, piani)</option></select></div>
<div><label>Versione</label><input type="text" id="m_ver"></div><div class="tutta" style="grid-column:2/-1"><label>Fonte (link o riferimento normativo)</label><input type="text" id="m_fonte"></div>
<div class="tutta"><label>Descrizione</label><textarea id="m_desc"></textarea></div></div></section>
<section class="lungo"><h2>Da dove partire</h2><div class="campi">
<div class="tutta" style="grid-column:1/3"><label>Corpus di prova (cartella)</label><input type="text" id="p_cart" placeholder="~/Downloads/piao/txt"><div id="p_sf" class="sf"></div></div>
<div><label>Filtro sui file</label><input type="text" id="p_filtro"></div><div><label>&nbsp;</label><button class="sec" id="p_bsf" style="margin:0">Sfoglia</button></div>
<div class="tutta" style="grid-column:1/3"><label>Documento di riferimento (schema ufficiale: PDF, DOCX, TXT) o modello/schema JSON da importare</label><input type="text" id="r_file" placeholder="~/Downloads/bando_tipo_1_2021.pdf"><div id="r_sf" class="sf"></div></div>
<div><label>&nbsp;</label><button class="sec" id="r_bsf" style="margin:0">Sfoglia</button></div><div></div>
</div><div class="riga"><button class="sec" id="dadoc">Sezioni dal documento di riferimento</button><button class="sec" id="dacorpus">Sezioni emerse dal corpus</button><button id="prova">Prova sul corpus</button></div>
<p class="nota">Le proposte sostituiscono le sezioni in tabella; poi si correggono a mano. La prova si ripete da sola a ogni modifica, se il corpus è indicato.</p></section>
<section class="lungo"><h2>Sezioni: i punti omologhi <span id="edcop"></span></h2><table class="ed" id="sez"></table><div class="riga"><button class="sec" id="addsez">+ sezione</button><button id="salva">Salva nella libreria</button><button class="sec" id="usa">Salva e usa per l'analisi</button></div><div id="ederr"></div></section>
<section><h2>Documenti × sezioni <span id="edk"></span></h2><svg id="edmat" viewBox="0 0 640 60"></svg><p class="nota">Una riga per documento, una colonna per sezione: pieno = riconosciuta, vuoto = mancante; il numero a destra conta le inversioni d'ordine rispetto al modello. Le righe sotto la linea tratteggiata hanno troppe poche sezioni e restano fuori dall'analisi.</p></section>
<section><h2>Titoli frequenti senza sezione</h2><div id="cand"></div><p class="nota">Titoli che compaiono in molti documenti ma che nessuna sezione del modello riconosce: candidati da aggiungere (o segno che un'espressione è troppo stretta).</p></section>
</main></div><div class="tip" id="tip"></div>
<script>
const $=s=>document.querySelector(s),NS='http://www.w3.org/2000/svg';
const el=(t,a={},p)=>{const e=document.createElementNS(NS,t);for(const k in a)e.setAttribute(k,a[k]);if(p)p.appendChild(e);return e};
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const tip=$('#tip');const mostra=(e,t)=>{tip.innerHTML=t;tip.style.display='block';tip.style.left=Math.min(e.clientX+12,innerWidth-390)+'px';tip.style.top=(e.clientY+12)+'px'};const nasc=()=>tip.style.display='none';
const PAL=["#4fd1e0","#ffb547","#c79bff","#6fdc8c","#ff7a70","#f29ad8","#9ab6ff","#e8d36a","#7fe0c8","#ff9f5a"];
let MOD_URL=undefined,ESAME=null,ESAMEP=null,POP=null,CONF=null,DOCS=[],CFRAF=0,LIB=null,ED=null,PROVA=null,TPROVA=0,PROVANDO=false,RIPROVA=false;
let ID=null,ES=null,CHIAVI=[],TIT={},SKN=0,MORF=null,ALB=null,SUP={},GRUPPI=[],SERIE={mp:[],ml:[],bs:[]},TOT=1,OTU={},RETE=null;
const cod=n=>OTU[n]?OTU[n].codice:n, colC=n=>OTU[n]?OTU[n].colore:'#d9e4e8';
const colK=k=>{const i=CHIAVI.indexOf(k);return i<0?'#33434b':`hsl(${(i*137.5)%360} 62% ${52+(i%3)*8}%)`};
function log(t,k=''){const d=document.createElement('div');d.innerHTML=(k?`<b>${esc(k)}</b> `:'')+t;$('#log').appendChild(d);$('#log').scrollTop=1e9}
function stato(t,p){$('#stato').textContent=t;if(p!=null)$('#barra i').style.width=Math.round(p*100)+'%'}
// ------------------------------------------------ sfoglia
// sfoglia(input, riquadro, file): naviga le cartelle; con file=true si sceglie anche un documento
async function sfogliaIn(inp,box,file,p){const r=await fetch('/cartelle?p='+encodeURIComponent(p||inp.value||'~')).then(r=>r.json());if(r.errore){log(esc(r.errore),'cartella');return}
 if(!file)inp.value=r.p;box.style.display='block';box.innerHTML=`<div data-p="${esc(r.su)}">↑ ..</div>`+r.cartelle.map(c=>`<div data-p="${esc(r.p+'/'+c)}">▸ ${esc(c)}</div>`).join('')+
 (file?r.file.map(f=>`<div data-f="${esc(r.p+'/'+f)}" style="color:var(--acc)">· ${esc(f)}</div>`).join(''):`<div style="color:var(--acc)">${r.documenti} documenti in questa cartella</div>`);
 box.querySelectorAll('[data-p]').forEach(d=>d.onclick=()=>sfogliaIn(inp,box,file,d.dataset.p));box.querySelectorAll('[data-f]').forEach(d=>d.onclick=()=>{inp.value=d.dataset.f;box.style.display='none'})}
const sfoglia=p=>sfogliaIn($('#cartella'),$('#sfoglia'),false,p);
$('#bsf').onclick=()=>sfoglia();
// ------------------------------------------------ avvio
$('#avvia').onclick=async()=>{const cfg={cartella:$('#cartella').value.trim(),filtro:$('#filtro').value.trim(),modello:$('#modello').value,esterni:$('#esterni').checked,
 morfometria:$('#morfometria').checked,mp:$('#mp').checked,ml:$('#ml').checked,bootstrap:+$('#bootstrap').value,partenze:+$('#partenze').value,seme:+$('#seme').value,
 processi:$('#processi').value?+$('#processi').value:null,rete:$('#rete').checked,ld:$('#ld').checked,eps:+$('#eps').value,max_mediani:+$('#maxmed').value,famiglie:[...document.querySelectorAll('.fam:checked')].map(x=>x.value),lento:$('#lento').checked,documento:$('#documento').value.trim()||null,selezione:$('#selezione').checked};
 if(!cfg.cartella){log('indica la cartella dei documenti','errore');return}
 azzera();const r=await fetch('/avvia',{method:'POST',body:JSON.stringify(cfg)}).then(r=>r.json());ID=r.id;$('#avvia').disabled=true;$('#ferma').disabled=false;
 ES=new EventSource('/flusso?id='+ID+'&da=0');ES.onmessage=m=>evento(JSON.parse(m.data));ES.onerror=()=>{}};
$('#ferma').onclick=()=>fetch('/ferma',{method:'POST',body:JSON.stringify({id:ID})});
function azzera(){$('#sk').innerHTML='';$('#sk').setAttribute('viewBox','0 0 600 40');SKN=0;$('#lm').innerHTML='';$('#albero').innerHTML='';$('#log').innerHTML='';$('#fine').innerHTML='';
 MORF=null;ALB=null;SUP={};GRUPPI=[];OTU={};RETE=null;ESAME=null;POP=null;$('#popsec').style.display='none';$('#selsec').style.display='none';$('#pop').innerHTML='';CONF=null;DOCS=[];$('#conf').innerHTML='';$('#cfsel').innerHTML='';$('#cfinfo').innerHTML='';$('#cfestr').innerHTML='';$('#cfk').textContent='';$('#rete').innerHTML='';$('#otu').innerHTML='';$('#ldd').innerHTML='';$('#ldc').getContext('2d').clearRect(0,0,520,520);SERIE={mp:[],ml:[],bs:[]};['#spmp','#spml','#spbs'].forEach(s=>$(s).innerHTML='');$('#selv').innerHTML='<option value="">— consenso —</option>';stato('avvio',0)}
// ------------------------------------------------ eventi
function evento(e){const t=e.tipo;
 if(t==='avvio')log(`cartella ${esc(e.cartella)} · ${e.processi} processi`,'avvio');
 else if(t==='esame'){ESAME=e.id;ESAMEP=e.percorso;log(`${esc(e.nome)} entra nel corpus come ${esc(e.id)} e sarà collocato nella popolazione`,'in esame')}
 else if(t==='popolazione'){POP=e;popolazione()}
 else if(t==='selezione'){selezione(e);log(`${e.siti_conservati} siti conservati · ${e.segnalate} sezioni segnalate su ${e.righe}`,'dN/dS')}
 else if(t==='documenti'){log(`${e.n} documenti`,'lettura');TOT=e.n;DOCS=e.nomi;opzioniConf()}
 else if(t==='confronto'){confronto(e);log(`${e.documenti.map(d=>esc(cod(d.id))).join(' · ')}: `+e.coppie.map(c=>`${(c.quota_da*100).toFixed(0)}% in comune`).join(', '),'confronto')}
 else if(t==='fase'){log(esc(e.testo),e.nome);stato(e.nome)}
 else if(t==='modello')log(e.righe.length+' punti omologhi emersi: '+e.righe.map(r=>esc(r.titolo)).slice(0,8).join(' · ')+'…','modello');
 else if(t==='scheletro')scheletro(e);
 else if(t==='chiavi'){CHIAVI=e.chiavi;TIT=e.titoli;ricolora()}
 else if(t==='gpa')gpa(e);
 else if(t==='morfospazio')morfospazio(e);
 else if(t==='matrice'){log(`${e.taxa} taxa · ${Math.round(e.caratteri)} caratteri (${Object.entries(e.famiglie).map(([k,v])=>v+' '+k).join(', ')}) · ${e.pattern} pattern · radice ${esc(e.esterno)}`,'matrice')}
 else if(t==='otu'){OTU=e.etichette;tabellaOtu();if(ALB)albero();opzioniConf();if(CONF)disegnaConf()}
 else if(t==='ld'){disegnaLD(e);log(`${e.caratteri.length} blocchi · r² medio ${e.r2_medio.toFixed(3)} · D' medio ${e.dprime_medio.toFixed(3)} · coppie incompatibili ${(e.incompatibili*100).toFixed(1)}%`,'LD')}
 else if(t==='rete_giro'){$('#rtk').textContent=`giro ${e.giro} · ${e.mediani} mediani`}
 else if(t==='rete'){RETE=e;reteDisegna();log(`${e.osservati} nodi osservati · ${e.mediani} mediani · ${e.archi.length} collegamenti · lunghezza ${e.lunghezza}${e.interrotta?' · interrotta: rete troppo reticolata, riduci ε':''}`,'network')}
 else if(t==='mp_giro'){SERIE.mp.push(e.lunghezza);spark('#spmp',SERIE.mp,'lunghezza MP',true)}
 else if(t==='ml_giro'){SERIE.ml.push(e.lnL);spark('#spml',SERIE.ml,'lnL ML',false)}
 else if(t==='albero'){ALB=e;if(e.metodo==='mp')log(`lunghezza ${e.lunghezza} · CI ${e.ci} · RI ${e.ri}`,'albero MP');else log(`lnL ${e.lnL}`,'albero ML');albero()}
 else if(t==='bootstrap'){SUP=e.supporti;SERIE.bs.push(e.fatte);stato(`bootstrap ${e.fatte}/${e.totale}`,e.fatte/e.totale);$('#clk').textContent=`bootstrap ${e.fatte}/${e.totale}`;aggiornaSupporti();sparkBs(e.fatte,e.totale)}
 else if(t==='gruppi'){GRUPPI=e.gruppi;albero();tabellaOtu();log(GRUPPI.length+' gruppi: '+GRUPPI.map(g=>`${g.nome} (${g.membri.length} doc, ${g.mp.toFixed(0)}/${g.ml.toFixed(0)})`).join(' · '),'gruppi')}
 else if(t==='fine'){stato(`fatto in ${e.durata} s`,1);log('report e file pronti','fine');$('#fine').innerHTML=e.file.map(f=>`<a href="/esiti/${ID}/${f}" target="_blank">${f}</a>`).join('');fineCorsa()}
 else if(t==='errore'){log(esc(e.messaggio),'errore');stato('errore');fineCorsa()}}
function fineCorsa(){$('#avvia').disabled=false;$('#ferma').disabled=true;if(ES)ES.close()}
// ------------------------------------------------ scheletri dal vivo
function scheletro(e){const s=$('#sk'),H=13,i=SKN++;s.setAttribute('viewBox',`0 0 600 ${Math.max(40,SKN*H+6)}`);
 const g=el('g',{},s);const tx=el('text',{x:2,y:i*H+10,'font-size':8.5,fill:'#8aa1aa'},g);tx.textContent=(e.id===ESAME?'★ ':'')+e.id.replace(/_disc.*|_disciplinare/,'').slice(0,22);if(e.id===ESAME){tx.setAttribute('fill','#ffb547');tx.setAttribute('font-weight',700)}
 e.sezioni.forEach(z=>{const r=el('rect',{x:130+z.a*465,y:i*H+2,width:Math.max(1,(z.b-z.a)*465-0.6),height:10,rx:1.5,fill:colK(z.omologo),'data-k':z.omologo||''},g);
  r.onmousemove=ev=>mostra(ev,`${esc(e.id)}<br>${esc(z.num)}. ${esc(z.titolo)}<br>${z.omologo?esc(TIT[z.omologo]||z.omologo):'<i>sezione propria</i>'}`);r.onmouseleave=nasc});
 if(e.anomalie.length){const m=el('circle',{cx:125,cy:i*H+7,r:3,fill:'var(--ko)'},g);m.onmousemove=ev=>mostra(ev,e.anomalie.join('<br>'));m.onmouseleave=nasc}
 $('#nsk').textContent=`${SKN}/${TOT}`;stato(`lettura ${SKN}/${TOT}`,SKN/TOT*0.2)}
function ricolora(){document.querySelectorAll('#sk rect').forEach(r=>r.setAttribute('fill',colK(r.dataset.k||null)))}
// ------------------------------------------------ landmark: Procrustes dal vivo
let BOX=null;
function cornice(punti){let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;punti.forEach(([x,y])=>{x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y)});
 const W=640,H=460,m=30,sc=Math.min((W-2*m)/(x1-x0||1),(H-2*m)/(y1-y0||1))*0.92,cx=(x0+x1)/2,cy=(y0+y1)/2;return{X:x=>W/2+(x-cx)*sc,Y:y=>H/2-(y-cy)*sc}}
function gpa(e){const s=$('#lm');s.innerHTML='';const tutti=e.allineate.flat().concat(e.consenso);if(!BOX||e.giro<2)BOX=cornice(tutti);const {X,Y}=BOX;
 assi(s);
 e.allineate.forEach(C=>C.forEach(([x,y],i)=>el('circle',{cx:X(x),cy:Y(y),r:2,fill:`hsl(${(i*137.5)%360} 62% ${52+(i%3)*8}%)`,'fill-opacity':.5},s)));
 el('path',{d:'M'+e.consenso.map(([x,y])=>X(x).toFixed(1)+','+Y(y).toFixed(1)).join('L'),fill:'none',stroke:'#fff','stroke-opacity':.7},s);
 e.consenso.forEach(([x,y])=>el('circle',{cx:X(x),cy:Y(y),r:4,fill:'none',stroke:'#fff','stroke-width':1.4},s));
 $('#lmk').textContent=`Procrustes · iterazione ${e.giro+1} · Δ ${e.delta.toExponential(1)}`;stato(`Procrustes ${e.giro+1}`,0.25)}
function assi(s){el('text',{x:8,y:452,'font-size':10,fill:'#7d929c'},s).textContent='posizione nel testo →';el('text',{x:8,y:14,'font-size':10,fill:'#7d929c'},s).textContent='↑ estensione (log, pesata)'}
function morfospazio(e){MORF=e;const sel=$('#selv');Object.keys(e.documenti).sort().forEach(k=>{const o=document.createElement('option');o.value=k;o.textContent=k+(e.documenti[k].anomala?' ⚠':'');sel.appendChild(o)});
 const a=e.allometria||{};log(`${e.usati.length} landmark · PC1 ${((e.pca?.varianza||[0])[0]*100).toFixed(1)}% · PC2 ${((e.pca?.varianza||[0,0])[1]*100).toFixed(1)}% · allometria R² ${a.r2_pc1}`,'morfospazio');
 const lontano=Object.keys(e.documenti).sort((p,q)=>e.documenti[q].distanza-e.documenti[p].distanza)[0];sel.value=lontano;anima(lontano)}
// TPS in JS (Bookstein 1989)
function U(r2){return r2===0?0:r2*Math.log(r2)}
function risolvi(A,b){const n=A.length;A=A.map((r,i)=>[...r,...b[i]]);const m=b[0].length;for(let c=0;c<n;c++){let p=c;for(let r=c+1;r<n;r++)if(Math.abs(A[r][c])>Math.abs(A[p][c]))p=r;[A[c],A[p]]=[A[p],A[c]];const v=A[c][c]||1e-12;for(let k=c;k<n+m;k++)A[c][k]/=v;for(let r=0;r<n;r++)if(r!==c){const f=A[r][c];if(f)for(let k=c;k<n+m;k++)A[r][k]-=f*A[c][k]}}return A.map(r=>r.slice(n))}
function tps(S,D){const n=S.length,L=[];for(let i=0;i<n+3;i++)L.push(new Array(n+3).fill(0));for(let i=0;i<n;i++){for(let j=0;j<n;j++){const dx=S[i][0]-S[j][0],dy=S[i][1]-S[j][1];L[i][j]=U(dx*dx+dy*dy)+(i===j?1e-9:0)}L[i][n]=1;L[i][n+1]=S[i][0];L[i][n+2]=S[i][1];L[n][i]=1;L[n+1][i]=S[i][0];L[n+2][i]=S[i][1]}
 const Y=[];for(let i=0;i<n+3;i++)Y.push(i<n?[D[i][0],D[i][1]]:[0,0]);const W=risolvi(L,Y);
 return(x,y)=>{let a=W[n][0]+W[n+1][0]*x+W[n+2][0]*y,b=W[n][1]+W[n+1][1]*x+W[n+2][1]*y;for(let i=0;i<n;i++){const dx=x-S[i][0],dy=y-S[i][1],u=U(dx*dx+dy*dy);a+=W[i][0]*u;b+=W[i][1]*u}return[a,b]}}
let ANIM=null;
function anima(k){if(!MORF)return;cancelAnimationFrame(ANIM);const C=MORF.consenso,d=k?MORF.documenti[k]:null,amp=+$('#amp').value;$('#ampv').textContent='×'+amp;
 const D=d?d.configurazione:C,t0=performance.now(),dur=1400;const box=cornice(C.concat(D.map((p,i)=>[C[i][0]+(p[0]-C[i][0])*amp,C[i][1]+(p[1]-C[i][1])*amp])));
 const mancanti=new Set((d?.mancanti||[]).map(x=>MORF.usati.indexOf(x)));
 function frame(now){const f=Math.min(1,(now-t0)/dur),e=f<.5?2*f*f:1-Math.pow(-2*f+2,2)/2,a=e*amp;const T=D.map((p,i)=>[C[i][0]+(p[0]-C[i][0])*a,C[i][1]+(p[1]-C[i][1])*a]);
  disegnaGriglia(C,T,box,mancanti,k,d);if(f<1)ANIM=requestAnimationFrame(frame)}ANIM=requestAnimationFrame(frame)}
function disegnaGriglia(C,T,{X,Y},mancanti,k,d){const s=$('#lm');s.innerHTML='';assi(s);const f=tps(C,T);let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;C.forEach(([x,y])=>{x0=Math.min(x0,x);y0=Math.min(y0,y);x1=Math.max(x1,x);y1=Math.max(y1,y)});
 const px=(x1-x0)*.1,py=(y1-y0)*.1;x0-=px;x1+=px;y0-=py;y1+=py;const N=14,P=26;
 for(let i=0;i<=N;i++){const xa=x0+(x1-x0)*i/N,ya=y0+(y1-y0)*i/N;let a='',b='';for(let j=0;j<=P;j++){const q=f(xa,y0+(y1-y0)*j/P),r=f(x0+(x1-x0)*j/P,ya);a+=(j?'L':'M')+X(q[0]).toFixed(1)+','+Y(q[1]).toFixed(1);b+=(j?'L':'M')+X(r[0]).toFixed(1)+','+Y(r[1]).toFixed(1)}
  el('path',{d:a,fill:'none',stroke:'#24505c','stroke-width':.8},s);el('path',{d:b,fill:'none',stroke:'#24505c','stroke-width':.8},s)}
 C.forEach(([x,y],i)=>{const c=`hsl(${(i*137.5)%360} 62% ${52+(i%3)*8}%)`;const [u,v]=T[i];el('line',{x1:X(x),y1:Y(y),x2:X(u),y2:Y(v),stroke:c,'stroke-width':1.3},s);el('circle',{cx:X(x),cy:Y(y),r:3,fill:'none',stroke:c},s);
  const p=el('circle',{cx:X(u),cy:Y(v),r:mancanti.has(i)?6:4.5,fill:mancanti.has(i)?'none':c,stroke:mancanti.has(i)?c:'#070c10','stroke-dasharray':mancanti.has(i)?'2 2':''},s);
  p.onmousemove=e=>mostra(e,`${i+1}. ${esc(TIT[MORF.usati[i]]||MORF.usati[i])}${mancanti.has(i)?'<br><i>omessa: stimata dal consenso</i>':''}`);p.onmouseleave=nasc;
  el('text',{x:X(u)+6,y:Y(v)-5,'font-size':9,fill:'#9fb3bb'},s).textContent=i+1});
 $('#lmk').textContent=k?`${k} · distanza ${d.distanza.toFixed(3)} · energia ${d.energia.toFixed(2)}`:'consenso'}
$('#selv').onchange=e=>anima(e.target.value);$('#amp').oninput=()=>anima($('#selv').value);
// ------------------------------------------------ grafici di avanzamento
function spark(sel,v,et,giu){const s=$(sel);s.innerHTML='';if(v.length<1)return;const lo=Math.min(...v),hi=Math.max(...v),X=i=>4+i/(Math.max(v.length-1,1))*292,Y=x=>46-(x-lo)/((hi-lo)||1)*34;
 el('path',{d:'M'+v.map((x,i)=>X(i).toFixed(1)+','+Y(x).toFixed(1)).join('L'),fill:'none',stroke:'var(--acc)','stroke-width':1.6},s);
 el('text',{x:4,y:10,'font-size':10,fill:'#7d929c'},s).textContent=`${et}: ${(+v[v.length-1]).toFixed(giu?0:2)} (giro ${v.length})`}
function sparkBs(f,tot){const s=$('#spbs');s.innerHTML='';el('rect',{x:4,y:24,width:292,height:12,rx:3,fill:'#1c2a32'},s);el('rect',{x:4,y:24,width:292*f/tot,height:12,rx:3,fill:'var(--acc)'},s);
 el('text',{x:4,y:10,'font-size':10,fill:'#7d929c'},s).textContent=`bootstrap: ${f}/${tot} repliche`}
// ------------------------------------------------ cladogramma
function foglie(n){return n.nome!==undefined?[n]:n.c.flatMap(foglie)}
function scala(m){const o=m/5,p=Math.pow(10,Math.floor(Math.log10(o)));for(const k of[1,2,5,10])if(k*p>=o)return k*p;return 10*p}
function albero(){if(!ALB)return;const s=$('#albero');s.innerHTML='';const R=ALB.albero,F=foglie(R),H=16,top=24,W=1100,sx=14,dx=310;const maxx=Math.max(...F.map(f=>f.x))||1;
 const X=x=>sx+x/maxx*(W-sx-dx),y=new Map();F.forEach((f,i)=>y.set(f,top+i*H));const yp=n=>{if(y.has(n))return y.get(n);const v=(yp(n.c[0])+yp(n.c[n.c.length-1]))/2;y.set(n,v);return v};yp(R);
 const Hh=top+F.length*H+46;s.setAttribute('viewBox',`0 0 ${W} ${Hh}`);
 const col={};GRUPPI.forEach((g,i)=>g.membri.forEach(m=>col[m]=PAL[i%PAL.length]));
 GRUPPI.forEach((g,i)=>{const ys=F.filter(f=>g.membri.includes(f.nome)).map(f=>y.get(f));if(!ys.length)return;const c=PAL[i%PAL.length];
  el('rect',{x:sx,y:Math.min(...ys)-H/2+1,width:W-sx-8,height:Math.max(...ys)-Math.min(...ys)+H-2,fill:c,'fill-opacity':.08,rx:4,class:'nodo'},s);
  const xb=W-30;el('path',{d:`M${xb},${Math.min(...ys)-5}h6V${Math.max(...ys)+5}h-6`,fill:'none',stroke:c,'stroke-width':2},s);
  el('text',{x:xb+10,y:(Math.min(...ys)+Math.max(...ys))/2+5,'font-size':14,'font-weight':700,fill:c},s).textContent=g.nome});
 el('text',{x:sx,y:13,'font-size':12,fill:'#d9e4e8'},s).textContent=ALB.metodo==='ml'?`Albero ML migliore (lnL ${ALB.lnL})`:`Albero MP migliore (lunghezza ${ALB.lunghezza}, CI ${ALB.ci}, RI ${ALB.ri})`;
 const vai=(n,xp)=>{const xn=X(n.x),yn=y.get(n);el('path',{d:`M${X(xp).toFixed(1)},${yn.toFixed(1)}H${xn.toFixed(1)}`,stroke:'#8aa1aa','stroke-width':1.3,fill:'none',class:'nodo'},s);
  if(n.nome!==undefined){const est=n.nome.startsWith('[');el('rect',{x:xn+4,y:yn-4.5,width:9,height:9,rx:2,fill:colC(n.nome)},s);
   const t=el('text',{x:xn+17,y:yn+4,'font-size':10.5,fill:est?'#7d929c':(col[n.nome]||'#d9e4e8'),'font-style':est?'italic':'normal','font-weight':col[n.nome]?600:400},s);t.textContent=(n.nome===ESAME?'★ ':'')+cod(n.nome);if(n.nome===ESAME){t.setAttribute('fill','#ffb547');t.setAttribute('font-weight',700)}
   if(!est){t.setAttribute('class','foglia');t.onclick=()=>apriFascicolo(n.nome)}
   t.onmousemove=ev=>mostra(ev,`<b>${esc(cod(n.nome))}</b> ${esc(n.nome)}<br>${esc(OTU[n.nome]?.categoria||'')} ${esc(OTU[n.nome]?.anno||'')} ${esc(OTU[n.nome]?.modello||'')}${est?'':'<br><span style="color:var(--acc)">clic: apri come fascicolo</span>'}`);t.onmouseleave=nasc;return}
  const ys=n.c.map(c=>y.get(c));el('path',{d:`M${xn.toFixed(1)},${Math.min(...ys).toFixed(1)}V${Math.max(...ys).toFixed(1)}`,stroke:'#8aa1aa','stroke-width':1.3,fill:'none'},s);
  if(n!==R){const t=el('text',{x:xn-3,y:yn-3,'font-size':9,'text-anchor':'end',class:'sup','data-s':n.s,fill:'#61747c'},s);t.textContent=''}
  n.c.forEach(c=>vai(c,n.x))};R.c.forEach(c=>vai(c,R.x));
 const sc=scala(maxx),yb=Hh-20;el('path',{d:`M${sx},${yb}h${(sc/maxx*(W-sx-dx)).toFixed(1)}M${sx},${yb-4}v8M${(sx+sc/maxx*(W-sx-dx)).toFixed(1)},${yb-4}v8`,stroke:'#d9e4e8','stroke-width':1.6},s);
 el('text',{x:sx,y:yb+15,'font-size':10.5,fill:'#d9e4e8'},s).textContent=`${sc} ${ALB.metodo==='ml'?'cambiamenti attesi per carattere':'passi'}`;
 el('text',{x:W-10,y:yb+15,'font-size':10,'text-anchor':'end',fill:'#7d929c'},s).textContent='ai nodi: bootstrap MP/ML (%), in chiaro ≥ 70';
 aggiornaSupporti()}
function aggiornaSupporti(){document.querySelectorAll('#albero .sup').forEach(t=>{const v=SUP[t.dataset.s];if(!v)return;t.textContent=`${v[0].toFixed(0)}/${v[1].toFixed(0)}`;const f=Math.max(v[0],v[1]);
 t.setAttribute('fill',f>=70?'#e6f4f7':f>=50?'#9fb3bb':'#4f646c');t.setAttribute('font-weight',f>=70?700:400)})}
// ------------------------------------------------ tabella OTU
function tabellaOtu(){const v=Object.entries(OTU).sort((a,b)=>a[1].codice.localeCompare(b[1].codice));const cats=[...new Set(v.map(x=>x[1].categoria))];
 $('#otk').textContent=`${v.length} foglie · ${cats.length} categorie`;
 const leg=cats.map(c=>{const x=v.find(y=>y[1].categoria===c)[1];return `<span style="display:inline-block;margin:0 10px 4px 0;font:11.5px var(--mono)"><i style="display:inline-block;width:10px;height:10px;border-radius:2px;background:${x.colore};margin-right:4px"></i>${esc(c)}</span>`}).join('');
 $('#otu').innerHTML=`<div>${leg}</div><table style="width:100%;border-collapse:collapse;font-size:12px"><tr style="color:#7d929c;text-align:left"><th>Codice</th><th>Categoria</th><th>Anno</th><th>Modello</th><th>Gruppo</th><th>Documento</th></tr>`+
  v.map(([n,x])=>`<tr style="border-bottom:1px solid #1c2a32"><td style="font-family:var(--mono);color:${x.colore};font-weight:600">${esc(x.codice)}</td><td>${esc(x.categoria)}</td><td>${esc(x.anno)}</td><td>${esc(x.modello||'')}</td><td>${GRUPPI.filter(g=>g.membri.includes(n)).map(g=>g.nome).join('')}</td><td style="font-family:var(--mono);font-size:11px">${esc(n)}</td></tr>`).join('')+'</table>'}
// ------------------------------------------------ linkage disequilibrium
function disegnaLD(e){const c=$('#ldc'),x=c.getContext('2d'),n=e.r2.length,px=520/n;x.clearRect(0,0,520,520);
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){const v=i===j?1:e.r2[i][j];x.fillStyle=`hsl(${190-v*190} 80% ${8+v*55}%)`;x.fillRect(j*px,i*px,Math.ceil(px),Math.ceil(px))}
 $('#ldk').textContent=`${n} blocchi · incompatibili ${(e.incompatibili*100).toFixed(1)}%`;
 c.onmousemove=ev=>{const r=c.getBoundingClientRect(),j=Math.floor((ev.clientX-r.left)/r.width*n),i=Math.floor((ev.clientY-r.top)/r.height*n);if(i>=0&&j>=0&&i<n&&j<n)mostra(ev,`r² ${e.r2[i][j].toFixed(2)}<br>«${esc(e.nomi[i])}»<br>«${esc(e.nomi[j])}»`)};c.onmouseleave=nasc;
 const s=$('#ldd');s.innerHTML='';const D=e.decadimento||[];if(!D.length)return;const X=i=>40+i/(D.length-1||1)*460,Y=v=>130-v*110;
 el('path',{d:'M40,130H500M40,20V130',stroke:'#2a3a42'},s);
 el('path',{d:'M'+D.map((d,i)=>X(i)+','+Y(d.r2)).join('L'),fill:'none',stroke:'var(--acc)','stroke-width':2},s);
 el('path',{d:'M'+D.map((d,i)=>X(i)+','+Y(d.incompatibili)).join('L'),fill:'none',stroke:'var(--warn)','stroke-width':2,'stroke-dasharray':'4 3'},s);
 D.forEach((d,i)=>{const t=el('text',{x:X(i),y:146,'font-size':9,'text-anchor':'middle',fill:'#7d929c'},s);t.textContent=d.a});
 el('text',{x:44,y:14,'font-size':10,fill:'var(--acc)'},s).textContent='r² medio';el('text',{x:130,y:14,'font-size':10,fill:'var(--warn)'},s).textContent='quota incompatibili (4 gameti)';
 el('text',{x:500,y:14,'font-size':10,'text-anchor':'end',fill:'#7d929c'},s).textContent='distanza nel testo (parole) →'}
// ------------------------------------------------ network con disposizione a molle, dal vivo
let RAF=null;
function reteDisegna(){cancelAnimationFrame(RAF);const R=RETE,s=$('#rete');s.innerHTML='';const n=R.nodi,W=640,H=520;
 const dmax=Math.max(...R.archi.map(a=>a[2]))||1,L=a=>14+90*Math.sqrt(a[2]/dmax);
 const P=[...Array(n)].map((_,i)=>({x:W/2+Math.cos(i)*120*Math.random(),y:H/2+Math.sin(i)*120*Math.random(),vx:0,vy:0}));
 const gE=el('g',{},s),gN=el('g',{},s);
 const linee=R.archi.map(a=>{const l=el('line',{stroke:'#4a6068','stroke-width':1.2},gE);l.onmousemove=ev=>mostra(ev,`${a[2]} caratteri cambiano`);l.onmouseleave=nasc;return l});
 const nodi=[...Array(n)].map((_,i)=>{const g=el('g',{},gN);if(i<R.osservati){const m=R.membri[i],r=5+2.2*Math.sqrt(m.length);
   const cats={};m.forEach(x=>{const c=colC(x);cats[c]=(cats[c]||0)+1});let a0=0;const tot=m.length;
   Object.entries(cats).forEach(([c,k])=>{const a1=a0+k/tot*2*Math.PI;if(k===tot)el('circle',{r,fill:c,stroke:'#070c10','stroke-width':1.2},g);else el('path',{d:`M0,0L${r*Math.cos(a0)},${r*Math.sin(a0)}A${r},${r} 0 ${a1-a0>Math.PI?1:0} 1 ${r*Math.cos(a1)},${r*Math.sin(a1)}Z`,fill:c},g);a0=a1});
   const t=el('text',{x:r+3,y:3,'font-size':8.5,fill:'#c9d7dc'},g);t.textContent=m.map(cod).join(' ');g.onmousemove=ev=>mostra(ev,m.map(x=>`<b>${esc(cod(x))}</b> ${esc(x)}`).join('<br>'));g.onmouseleave=nasc}
  else el('circle',{r:2.6,fill:'#5d717a'},g);return g});
 let k=0;function passo(){k++;const T=Math.max(0.02,1-k/500);
  for(let i=0;i<n;i++){for(let j=i+1;j<n;j++){let dx=P[j].x-P[i].x,dy=P[j].y-P[i].y,d2=dx*dx+dy*dy+0.01,f=420/d2;P[i].vx-=dx*f;P[i].vy-=dy*f;P[j].vx+=dx*f;P[j].vy+=dy*f}}
  R.archi.forEach(a=>{const p=P[a[0]],q=P[a[1]];let dx=q.x-p.x,dy=q.y-p.y,d=Math.sqrt(dx*dx+dy*dy)+1e-6,f=(d-L(a))*0.06;p.vx+=dx/d*f;p.vy+=dy/d*f;q.vx-=dx/d*f;q.vy-=dy/d*f});
  P.forEach(p=>{p.vx+=(W/2-p.x)*0.002;p.vy+=(H/2-p.y)*0.002;p.x+=Math.max(-8,Math.min(8,p.vx*T));p.y+=Math.max(-8,Math.min(8,p.vy*T));p.vx*=0.6;p.vy*=0.6});
  let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;P.forEach(p=>{x0=Math.min(x0,p.x);y0=Math.min(y0,p.y);x1=Math.max(x1,p.x);y1=Math.max(y1,p.y)});const sc=Math.min((W-90)/(x1-x0||1),(H-40)/(y1-y0||1),1.6);
  const X=v=>20+(v-x0)*sc,Y=v=>20+(v-y0)*sc;
  R.archi.forEach((a,i)=>{linee[i].setAttribute('x1',X(P[a[0]].x));linee[i].setAttribute('y1',Y(P[a[0]].y));linee[i].setAttribute('x2',X(P[a[1]].x));linee[i].setAttribute('y2',Y(P[a[1]].y))});
  nodi.forEach((g,i)=>g.setAttribute('transform',`translate(${X(P[i].x).toFixed(1)},${Y(P[i].y).toFixed(1)})`));
  $('#rtk').textContent=`${R.osservati} osservati · ${R.mediani} mediani · disposizione ${Math.min(100,Math.round(k/5))}%`;
  if(k<500)RAF=requestAnimationFrame(passo);else window._reteXY=P.map(p=>[X(p.x),Y(p.y)])}
 RAF=requestAnimationFrame(passo)}

// ------------------------------------------------ viste e ambito
document.querySelectorAll('nav [data-v]').forEach(b=>b.onclick=()=>{document.querySelectorAll('nav [data-v]').forEach(x=>x.classList.toggle('on',x===b));
 document.querySelectorAll('.vista').forEach(v=>v.classList.toggle('on',v.id==='v-'+b.dataset.v));if(b.dataset.v==='modelli'&&!ED)nuovoModello()});
function vai(v){document.querySelector(`nav [data-v="${v}"]`).click()}
// ------------------------------------------------ libreria dei modelli
async function caricaLibreria(scegli){LIB=await fetch('/modelli').then(r=>r.json());$('#cartut').textContent=LIB.cartella_utente;
 const dom=document.querySelector('.dom .on').dataset.d,ms=LIB.modelli.filter(m=>(m.dominio||'pa')===dom),sel=$('#modello'),prima=scegli||sel.value;
 let h='';Object.entries(LIB.famiglie).forEach(([f,ids])=>{if(ids.length>1&&ids.some(i=>ms.find(m=>m.id===i)))h+=`<option value="${esc(f)}">${esc(f)} (il più adatto fra ${ids.length} modelli)</option>`});
 Object.entries(LIB.categorie).forEach(([c,nc])=>{const g=ms.filter(m=>(m.categoria||'altro')===c);if(g.length)h+=`<optgroup label="${esc(nc)}">`+g.map(m=>`<option value="${esc(m.id)}">${esc(m.nome)}${m.origine==='utente'?' ★':''}</option>`).join('')+'</optgroup>'});
 h+='<option value="emerso">Nessuno: modello emerso dal corpus</option>';sel.innerHTML=h;if([...sel.options].some(o=>o.value===prima))sel.value=prima;descriviModello();
 $('#lib').innerHTML=Object.entries(LIB.categorie).map(([c,nc])=>{const g=ms.filter(m=>(m.categoria||'altro')===c);return g.length?`<h3>${esc(nc)}</h3>`+g.map(m=>`<div data-id="${esc(m.id)}" class="${ED&&ED.id===m.id?'on':''}">${esc(m.nome)}<span class="badge">${m.origine==='utente'?'tuo':'distribuito'}</span><br><small>${m.sezioni} sezioni · ${esc(m.estrazione)}${m.famiglia?' · '+esc(m.famiglia):''}</small></div>`).join(''):''}).join('');
 $('#lib').querySelectorAll('[data-id]').forEach(d=>d.onclick=()=>apriModello(d.dataset.id));
 $('#m_cat').innerHTML=Object.entries(LIB.categorie).map(([c,nc])=>`<option value="${c}">${esc(nc)}</option>`).join('')}
function descriviModello(){const v=$('#modello').value,m=LIB&&LIB.modelli.find(x=>x.id===v);
 $('#desmod').innerHTML=v==='emerso'?'Le sezioni si ricavano dal corpus: allineamento multiplo dei titoli, tenute le colonne presenti in almeno metà dei documenti.':
 m?`${esc(m.descrizione||'')} <a href="#" id="apri_m">apri nell'editor</a>`:(LIB&&LIB.famiglie[v]?`Per ogni documento vince il modello della famiglia che riconosce più sezioni con meno inversioni: ${LIB.famiglie[v].map(esc).join(', ')}.`:'');
 const a=$('#apri_m');if(a)a.onclick=ev=>{ev.preventDefault();vai('modelli');apriModello(v)}}
$('#modello').onchange=descriviModello;
document.querySelectorAll('.dom button').forEach(b=>b.onclick=()=>{if(b.disabled)return;document.querySelectorAll('.dom button').forEach(x=>x.classList.toggle('on',x===b));caricaLibreria()});
// ------------------------------------------------ editor
function nuovoModello(){ED={nome:'',id:'',categoria:'atti',famiglia:'',estrazione:'numerata',versione:'',fonte:'',descrizione:'',dominio:'pa',sezioni:[]};PROVA=null;campi();righe();$('#edst').textContent='nuovo'}
async function apriModello(id){const m=await fetch('/modello?id='+encodeURIComponent(id)).then(r=>r.json());ED=m;PROVA=null;campi();righe();$('#edst').textContent=m.origine==='utente'?'tuo':'distribuito: salvando ne fai una copia tua';
 $('#lib').querySelectorAll('[data-id]').forEach(d=>d.classList.toggle('on',d.dataset.id===id));provaPresto()}
function campi(){$('#m_nome').value=ED.nome||'';$('#m_id').value=ED.id||'';$('#m_cat').value=ED.categoria||'altro';$('#m_fam').value=ED.famiglia||'';$('#m_est').value=ED.estrazione||'numerata';
 $('#m_ver').value=ED.versione||'';$('#m_fonte').value=ED.fonte||'';$('#m_desc').value=ED.descrizione||''}
function leggiCampi(){Object.assign(ED,{nome:$('#m_nome').value.trim(),id:$('#m_id').value.trim(),categoria:$('#m_cat').value,famiglia:$('#m_fam').value.trim()||undefined,estrazione:$('#m_est').value,
 versione:$('#m_ver').value.trim(),fonte:$('#m_fonte').value.trim(),descrizione:$('#m_desc').value.trim(),dominio:ED.dominio||'pa'});return ED}
['#m_nome','#m_id','#m_fam','#m_ver','#m_fonte','#m_desc'].forEach(s=>$(s).oninput=()=>leggiCampi());$('#m_cat').onchange=()=>leggiCampi();$('#m_est').onchange=()=>{leggiCampi();provaPresto()};
function righe(){const t=$('#sez'),cop={};(PROVA&&PROVA.sezioni||[]).forEach(s=>cop[s.chiave]=s);const tot=PROVA?PROVA.totale:0;
 t.innerHTML='<tr><th></th><th>Chiave</th><th>Titolo nel modello</th><th>Riconosce (espressione sul titolo in maiuscolo)</th><th>Documenti</th><th></th></tr>'+ED.sezioni.map((s,i)=>{const c=cop[s.chiave],q=c&&tot?c.documenti/tot:0;
  return `<tr data-i="${i}"><td class="mini"><button data-a="su">↑</button><button data-a="giu">↓</button></td><td style="width:15%"><input type="text" data-k="chiave" value="${esc(s.chiave)}"></td><td style="width:30%"><input type="text" data-k="titolo" value="${esc(s.titolo)}"></td>
  <td><input type="text" data-k="riconosci" value="${esc(s.riconosci)}" style="font-family:var(--mono)"></td><td style="white-space:nowrap">${c?`<span class="cop"><i style="width:${q*100}%;background:${q>.6?'var(--ok)':q>.3?'var(--warn)':'var(--ko)'}"></i></span> ${c.documenti}/${tot}`:'—'}</td><td class="mini"><button data-a="via" title="togli">✕</button></td></tr>`}).join('');
 t.querySelectorAll('input').forEach(x=>x.oninput=()=>{ED.sezioni[+x.closest('tr').dataset.i][x.dataset.k]=x.value;provaPresto()});
 t.querySelectorAll('button[data-a]').forEach(b=>b.onclick=()=>{const i=+b.closest('tr').dataset.i,a=b.dataset.a,S=ED.sezioni;
  if(a==='via')S.splice(i,1);else{const j=a==='su'?i-1:i+1;if(j<0||j>=S.length)return;[S[i],S[j]]=[S[j],S[i]]}righe();provaPresto()});
 $('#edcop').textContent=PROVA&&!PROVA.errori?`${PROVA.utilizzabili} documenti su ${PROVA.totale} utilizzabili (almeno ${PROVA.soglia} sezioni)`:`${ED.sezioni.length} sezioni`}
$('#addsez').onclick=()=>{ED.sezioni.push({chiave:'sezione-'+(ED.sezioni.length+1),titolo:'',riconosci:''});righe()};
$('#nuovo').onclick=nuovoModello;
$('#p_bsf').onclick=()=>sfogliaIn($('#p_cart'),$('#p_sf'),false);$('#r_bsf').onclick=()=>sfogliaIn($('#r_file'),$('#r_sf'),true);
async function chiedi(u,o){const r=await fetch(u,{method:'POST',body:JSON.stringify(o)});const j=await r.json();if(!r.ok||j.errore)throw new Error(j.errore||r.status);return j}
function errore(t){$('#ederr').innerHTML=t?`<div class="errori">${esc(t)}</div>`:''}
$('#dadoc').onclick=async()=>{const f=$('#r_file').value.trim();if(!f)return errore('indica il documento di riferimento');errore('');$('#edst').textContent='leggo il documento…';
 try{const r=await chiedi('/modelli/proponi',{da:'documento',percorso:f,estrazione:$('#m_est').value});if(r.modello){ED=Object.assign({categoria:'altro',dominio:'pa',estrazione:'forma'},r.modello);campi();righe();$('#edst').textContent=`modello importato: ${r.sezioni.length} sezioni${(r.modello.elementi||[]).length?', '+r.modello.elementi.length+' elementi attesi':''}`;provaPresto();return}ED.sezioni=r.sezioni;if(!ED.nome)$('#m_nome').value=ED.nome=f.split('/').pop().replace(/\.[^.]+$/,'');
  if(!ED.fonte)$('#m_fonte').value=ED.fonte=f.split('/').pop();$('#edst').textContent=`${r.sezioni.length} sezioni proposte dal documento`;righe();provaPresto()}catch(x){errore(x.message)}};
$('#dacorpus').onclick=async()=>{const c=$('#p_cart').value.trim();if(!c)return errore('indica la cartella del corpus');errore('');$('#edst').textContent='allineo i titoli del corpus…';
 try{const r=await chiedi('/modelli/proponi',{da:'corpus',cartella:c,filtro:$('#p_filtro').value.trim()});ED.sezioni=r.sezioni;$('#edst').textContent=`${r.sezioni.length} sezioni emerse dal corpus`;righe();provaPresto()}catch(x){errore(x.message)}};
function provaPresto(){clearTimeout(TPROVA);if($('#p_cart').value.trim()&&ED&&ED.sezioni.length)TPROVA=setTimeout(prova,700)}
async function prova(){const c=$('#p_cart').value.trim();if(!c)return errore('indica la cartella del corpus di prova');if(PROVANDO){RIPROVA=true;return}PROVANDO=true;$('#edk').textContent='prova in corso…';
 try{const r=await chiedi('/modelli/prova',{modello:leggiCampi().nome?ED:{...ED,nome:'prova'},cartella:c,filtro:$('#p_filtro').value.trim()});
  if(r.errori){errore(r.errori.join(' · '));$('#edk').textContent=''}else{errore('');PROVA=r;righe();matrice();candidati()}}catch(x){errore(x.message);$('#edk').textContent=''}
 PROVANDO=false;if(RIPROVA){RIPROVA=false;prova()}}
$('#prova').onclick=prova;$('#p_cart').onchange=provaPresto;$('#p_filtro').onchange=provaPresto;
function matrice(){const s=$('#edmat'),D=PROVA.documenti,K=PROVA.chiavi,cw=Math.min(22,420/Math.max(K.length,1)),rh=11,x0=150,top=70;s.innerHTML='';
 s.setAttribute('viewBox',`0 0 640 ${top+D.length*rh+10}`);K.forEach((k,j)=>{const t=el('text',{x:0,y:0,'font-size':9,fill:'#8fa4ad',transform:`translate(${x0+j*cw+cw/2+3},${top-4}) rotate(-60)`},s);t.textContent=k.slice(0,16)});
 let riga=0;D.forEach((d,i)=>{const y=top+i*rh;if(d.n<PROVA.soglia&&(i===0||D[i-1].n>=PROVA.soglia))el('line',{x1:0,x2:640,y1:y-1,y2:y-1,stroke:'#ff6b60','stroke-dasharray':'3 3'},s);
  el('text',{x:x0-6,y:y+8,'font-size':9,'text-anchor':'end',fill:d.n<PROVA.soglia?'#6b7d85':'#c9d7dc'},s).textContent=d.id.slice(0,24);
  const pr=new Set(d.presenti);K.forEach((k,j)=>{const r=el('rect',{x:x0+j*cw+1,y:y+1,width:cw-2,height:rh-2,rx:2,fill:pr.has(k)?colE(j):'none',stroke:pr.has(k)?'none':'#2a3a42'},s);
   r.onmousemove=ev=>mostra(ev,`${esc(d.id)}<br>${esc(k)}: ${pr.has(k)?'riconosciuta':'mancante'}`);r.onmouseleave=nasc});
  el('text',{x:x0+K.length*cw+6,y:y+8,'font-size':9,fill:d.inversioni?'#ffb547':'#55666e'},s).textContent=d.inversioni?`${d.inversioni} inv.`:'';});
 $('#edk').textContent=`${PROVA.totale} documenti`}
const colE=j=>`hsl(${(j*137.5)%360} 62% 55%)`;
function candidati(){const c=PROVA.candidati;$('#cand').innerHTML=c.length?c.map((x,i)=>`<div class="estr" data-i="${i}"><b>${x.documenti} doc</b> ${esc(x.titolo)} <span style="color:var(--acc)">+ aggiungi</span></div>`).join(''):'<p class="nota">Nessuno: il modello copre i titoli ricorrenti.</p>';
 $('#cand').querySelectorAll('[data-i]').forEach(d=>d.onclick=()=>{const x=c[+d.dataset.i],k=x.titolo.toLowerCase().normalize('NFKD').replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,30)||'sezione';
  ED.sezioni.push({chiave:ED.sezioni.some(s=>s.chiave===k)?k+'-2':k,titolo:x.titolo,riconosci:x.riconosci});righe();provaPresto()})}
async function salva(usa){leggiCampi();errore('');try{const r=await chiedi('/modelli/salva',{modello:ED});ED.id=r.id;$('#m_id').value=r.id;ED.origine='utente';
 $('#ederr').innerHTML=`<div class="ok">salvato in ${esc(r.percorso)}</div>`;await caricaLibreria(usa?r.id:undefined);if(usa){$('#modello').value=r.id;descriviModello();
 if($('#p_cart').value.trim()&&!$('#cartella').value.trim())$('#cartella').value=$('#p_cart').value.trim();vai('analisi')}}catch(x){errore(x.message)}}
$('#salva').onclick=()=>salva(false);$('#usa').onclick=()=>salva(true);
// ------------------------------------------------ confronto fra testi
function opzioniConf(){const scelti=new Set(CONF?CONF.documenti.map(d=>d.id):[]);$('#cfadd').innerHTML='<option value="">+ documento…</option>'+DOCS.filter(d=>!scelti.has(d)&&!(CONF&&chipIds().includes(d))).map(d=>`<option value="${esc(d)}">${esc(cod(d))} · ${esc(d)}</option>`).join('')}
const chipIds=()=>[...document.querySelectorAll('#cfsel .chip')].map(c=>c.dataset.i);
function chips(ids){$('#cfsel').innerHTML=ids.map(i=>`<span class="chip" data-i="${esc(i)}" style="border-color:${colC(i)}" title="${esc(i)} (clic per togliere)">${esc(cod(i))} ✕</span>`).join('');
 $('#cfsel').querySelectorAll('.chip').forEach(c=>c.onclick=()=>{c.remove();opzioniConf()})}
$('#cfadd').onchange=()=>{const v=$('#cfadd').value;if(!v)return;const ids=chipIds();if(ids.length>=6)return log('al massimo sei documenti','confronto');chips([...ids,v]);opzioniConf()};
$('#cfgo').onclick=async()=>{const ids=chipIds();if(ids.length<2||!ID)return log('scegli almeno due documenti di un\'analisi avviata','confronto');$('#cfk').textContent='calcolo…';
 try{confronto(await chiedi('/confronto',{id:ID,documenti:ids}))}catch(x){log(esc(x.message),'confronto')}};
function confronto(e){CONF=e;chips(e.documenti.map(d=>d.id));opzioniConf();disegnaConf()}
function disegnaConf(){cancelAnimationFrame(CFRAF);const E=CONF,s=$('#conf'),n=E.documenti.length,W=1100,H=460,top=40,bot=14,cw=24,m=60,gap=(W-2*m-cw)/Math.max(n-1,1),hh=H-top-bot;
 s.setAttribute('viewBox',`0 0 ${W} ${H}`);s.innerHTML='';const X=i=>m+i*gap,Y=f=>top+f*hh,lay=el('g',{},s),cols=el('g',{},s);
 E.documenti.forEach((d,i)=>{el('rect',{x:X(i),y:top,width:cw,height:hh,fill:'#16232a',rx:3},cols);
  d.sezioni.forEach(z=>{const r=el('rect',{x:X(i),y:Y(z.a),width:cw,height:Math.max(1,(z.b-z.a)*hh),fill:colK(z.omologo),opacity:.9},cols);r.onmousemove=ev=>mostra(ev,`<b>${esc(cod(d.id))}</b> ${esc(z.titolo)}<br>sezione del modello: ${esc(TIT[z.omologo]||z.omologo||'—')}`);r.onmouseleave=nasc});
  const t=el('text',{x:X(i)+cw/2,y:top-20,'text-anchor':'middle','font-size':12,'font-weight':700,fill:colC(d.id)},cols);t.textContent=cod(d.id);
  el('text',{x:X(i)+cw/2,y:top-7,'text-anchor':'middle','font-size':9.5,fill:'#7d929c'},cols).textContent=`${(d.parole/1000).toFixed(1)}k parole`});
 const COL={'in sede':['#4fd1e0',.26],'spostato':['#ffb547',.6],'fuori modello':['#8aa1aa',.22]},tutti=[];
 E.coppie.forEach((c,p)=>c.tratti.forEach(t=>tutti.push([p,t])));tutti.sort((a,b)=>a[1].a[0]-b[1].a[0]);
 const vis=E.coppie.map(()=>0);let k=0;const passo=Math.max(1,Math.ceil(tutti.length/90));
 function nastro(p,t){const x0=X(p)+cw,x1=X(p+1),xm=(x0+x1)/2,a0=Y(t.a[0]),a1=Math.max(Y(t.a[1]),a0+.7),b0=Y(t.b[0]),b1=Math.max(Y(t.b[1]),b0+.7),[c,o]=COL[t.stato];
  const g=el('path',{d:`M${x0},${a0}C${xm},${a0} ${xm},${b0} ${x1},${b0}L${x1},${b1}C${xm},${b1} ${xm},${a1} ${x0},${a1}Z`,fill:c,'fill-opacity':o,stroke:c,'stroke-opacity':o*.6,'stroke-width':.3},lay);
  g.onmousemove=ev=>mostra(ev,`<b>${t.parole} parole</b> · ${t.stato}<br>${esc(TIT[t.sez_a]||t.sez_a||'fuori sezione')} → ${esc(TIT[t.sez_b]||t.sez_b||'fuori sezione')}${t.estratto?'<br><i>«'+esc(t.estratto.slice(0,160))+'…»</i>':''}`);g.onmouseleave=nasc;t._g=g}
 function frame(){for(let j=0;j<passo&&k<tutti.length;j++,k++){const [p,t]=tutti[k];nastro(p,t);vis[p]+=t.parole}
  $('#cfinfo').innerHTML=E.coppie.map((c,p)=>`<b style="color:${colC(c.da)}">${esc(cod(c.da))}</b> → <b style="color:${colC(c.a)}">${esc(cod(c.a))}</b>: ${(100*vis[p]/Math.max(E.documenti[p].parole,1)).toFixed(1)}% del primo in comune`+(k>=tutti.length?` (${(c.quota_a*100).toFixed(1)}% del secondo) · in sede ${(c.stati['in sede']*100).toFixed(0)}%, spostato ${(c.stati['spostato']*100).toFixed(0)}%, fuori modello ${(c.stati['fuori modello']*100).toFixed(0)}% · ${c.tratti.length} tratti`:'')).join('<br>');
  $('#cfk').textContent=k<tutti.length?`${k}/${tutti.length} tratti`:`${tutti.length} tratti di almeno ${E.n} parole`;
  if(k<tutti.length)CFRAF=requestAnimationFrame(frame);else estratti()}
 frame()}
function estratti(){const v=[];CONF.coppie.forEach(c=>c.tratti.forEach(t=>{if(t.estratto)v.push([c,t])}));v.sort((a,b)=>b[1].parole-a[1].parole);
 $('#cfestr').innerHTML=v.slice(0,8).map(([c,t],i)=>`<div class="estr" data-i="${i}"><b>${t.parole} parole · ${esc(cod(c.da))}→${esc(cod(c.a))} · ${t.stato}</b> «${esc(t.estratto)}…»</div>`).join('');
 $('#cfestr').querySelectorAll('.estr').forEach(d=>{const t=v[+d.dataset.i][1];d.onmouseenter=()=>{t._g&&t._g.setAttribute('stroke','#fff');t._g&&t._g.setAttribute('stroke-width',1.5)};d.onmouseleave=()=>{t._g&&t._g.setAttribute('stroke-width',.3);t._g&&t._g.setAttribute('stroke',COLS(t.stato))}})}
const COLS=s=>({'in sede':'#4fd1e0','spostato':'#ffb547','fuori modello':'#8aa1aa'})[s];

// ------------------------------------------------ ponti fra fascicolo e corpus
async function apriFascicolo(id){try{const r=id===ESAME&&ESAMEP?await chiedi('/fascicolo/prepara',{percorso:ESAMEP}):await chiedi('/fascicolo/da-corpus',{cartella:$('#cartella').value.trim(),id});
 window.open('/fascicolo?caso='+encodeURIComponent(r.caso))}catch(x){log(esc(x.message),'fascicolo')}}
$('#bdoc').onclick=()=>sfogliaIn($('#documento'),$('#sfdoc'),true,$('#documento').value.trim()?$('#documento').value.trim().replace(/\/[^\/]*$/,''):($('#cartella').value||'~'));
(function(){const q=new URLSearchParams(location.search);if(q.get('cartella'))$('#cartella').value=q.get('cartella');if(q.get('documento'))$('#documento').value=q.get('documento');
 if(q.get('modello'))MOD_URL=q.get('modello')})();
function popolazione(){const P=POP;$('#popsec').style.display='block';$('#popk').textContent=cod(P.id);
 if(!P.incluso){$('#pop').innerHTML=`<p class="nota" style="color:var(--warn)">${esc(P.motivo)}</p>`;return}
 const f=P.forma||{},z=P.sezioni||{},par=P.parenti||[],v=P.vicini||[];
 const sup=s=>s?`${s[0].toFixed(0)}/${s[1].toFixed(0)}`:'—';
 let h=`<div class="kp"><div><b>${f.distanza!=null?f.distanza.toFixed(3):'—'}</b><span>distanza di Procrustes dal consenso${f.percentile!=null?` · più lontano del ${f.percentile.toFixed(0)}% del corpus`:''}${f.anomala?' · <b style="display:inline;font-size:12px;color:var(--ko)">forma anomala</b>':''}${f.nota?' · '+esc(f.nota):''}</span></div>
 <div><b>${(z.presenti||[]).length}/${(z.presenti||[]).length+(z.mancanti||[]).length}</b><span>sezioni del modello ${esc(z.modello||'')} riconosciute · ${z.inversioni||0} inversioni d'ordine</span></div>
 <div><b>${par.length?par[0].documenti.map(cod).join(', '):'—'}</b><span>parente più stretto nell'albero · sostegno MP/ML ${par.length?sup(par[0].supporto):'—'}</span></div>
 <div><b>${v.length&&v[0].quota_testo!=null?(v[0].quota_testo*100).toFixed(0)+'%':'—'}</b><span>del testo in comune con ${v.length?esc(cod(v[0].id)):'—'}, il documento più vicino</span></div>
 <div><b>${P.gruppo||'—'}</b><span>gruppo del cladogramma (ML ≥ 70)</span></div></div>`;
 if((z.mancanti||[]).length)h+=`<p class="nota"><b style="color:var(--warn)">Sezioni del modello non riconosciute:</b> ${z.mancanti.map(esc).join(' · ')}. Prima di concluderne l'assenza, controlla che non abbiano solo un titolo diverso.</p>`;
 if(par.length>1)h+=`<p class="nota">Cerchio più ampio: ${par[1].documenti.map(x=>esc(cod(x))).join(', ')} (sostegno ${sup(par[1].supporto)}).</p>`;
 h+=`<table><tr><th>Documento vicino</th><th>Blocchi condivisi</th><th>Testo in comune</th><th>In sede / spostato / fuori</th><th>Brano più lungo</th><th></th></tr>`+v.map((x,i)=>`<tr><td style="color:${colC(x.id)};font-weight:600">${esc(cod(x.id))}<br><span style="color:var(--mute);font-weight:400;font-size:11px">${esc(x.id)}</span></td>
  <td>${(x.somiglianza*100).toFixed(0)}%</td><td>${x.quota_testo!=null?`${(x.quota_testo*100).toFixed(1)}% del documento · ${(x.quota_altro*100).toFixed(1)}% dell'altro`:'—'}</td>
  <td>${x.stati?`${(x.stati['in sede']*100).toFixed(0)} / ${(x.stati['spostato']*100).toFixed(0)} / ${(x.stati['fuori modello']*100).toFixed(0)}%`:'—'}</td><td style="font-size:12px;color:#b8c7cd">${x.estratto?'«'+esc(x.estratto.slice(0,170))+'…»':''}</td>
  <td><button class="sec" style="margin:0;width:auto;padding:4px 8px;font-size:11.5px" data-i="${i}">confronta</button></td></tr>`).join('')+'</table>';
 $('#pop').innerHTML=h;$('#pop').querySelectorAll('button[data-i]').forEach(b=>b.onclick=async()=>{const x=v[+b.dataset.i];try{confronto(await chiedi('/confronto',{id:ID,documenti:[P.id,x.id]}));$('#conf').scrollIntoView({behavior:'smooth'})}catch(e){log(esc(e.message),'confronto')}})}

// ------------------------------------------------ selezione sulle clausole
function selezione(e){$('#selsec').style.display='block';$('#selk').textContent=`${e.siti_conservati} siti conservati · ${e.segnalate} segnalate`;
 const v=e.profilo.filter(p=>p.omega!=null&&p.siti_N>0),s=$('#selsvg'),H=17,top=22,sx=130,W=520,lo=-2,hi=1;s.innerHTML='';s.setAttribute('viewBox',`0 0 ${W} ${top+v.length*H+10}`);
 const X=w=>sx+(Math.min(Math.max(Math.log10(Math.max(w,.01)),lo),hi)-lo)/(hi-lo)*(W-sx-12);
 [.01,.1,1,10].forEach(t=>{el('line',{x1:X(t),x2:X(t),y1:top-4,y2:top+v.length*H,stroke:t===1?'#ffb547':'#26353d','stroke-dasharray':t===1?'4 3':''},s);el('text',{x:X(t),y:top-8,'font-size':9,fill:'#7d929c','text-anchor':'middle'},s).textContent=t});
 v.forEach((p,i)=>{const y=top+i*H;el('text',{x:sx-6,y:y+11,'font-size':10,fill:'#c9d7dc','text-anchor':'end'},s).textContent=p.sezione;
  const r=el('rect',{x:X(.01),y:y+3,width:0,height:10,rx:2,fill:p.omega<1?'#4fd1e0':'#ff7a70',opacity:.85},s);setTimeout(()=>{r.style.transition='width .8s';r.setAttribute('width',Math.max(X(p.omega)-X(.01),1))},60*i);
  r.onmousemove=ev=>mostra(ev,`<b>${esc(p.sezione)}</b> ω ${p.omega.toFixed(2)}<br>dN ${p.dN.toFixed(4)} su ${p.siti_N} siti · dS ${p.dS.toFixed(4)} su ${p.siti_S}<br>${p.documenti} documenti`);r.onmouseleave=nasc});
 $('#seltab').innerHTML='<table style="width:100%;border-collapse:collapse;font-size:12px">'+e.classifica.map(x=>`<tr style="border-bottom:1px solid var(--line)"><td style="padding:4px;color:${colC(x.documento)};font-weight:600">${esc(cod(x.documento))}${x.segnalata?' ●':''}<br><span style="color:var(--mute);font-weight:400">${esc(x.sezione)}</span></td>
  <td style="padding:4px">${x.N} su ${x.siti_N}<br><span style="color:var(--mute)">attesi ${x.atteso_N.toFixed(2)} · p ${x.p.toExponential(1)}</span></td><td style="padding:4px;color:#b8c7cd">${x.esempi.slice(0,2).map(q=>`…${esc(q.contesto)} <b>${esc(q.famiglia)}</b> → <b style="color:var(--ko)">${esc(q.documento)}</b>`).join('<br>')}</td></tr>`).join('')+'</table>'}
caricaLibreria(MOD_URL);
</script></body></html>"""
