"""atlas.html: one page, no server. The pictures sit beside it in img/."""
import json
import os


def write(out, res, items):
    data = json.dumps(dict(res=res, items=items), default=float, separators=(',', ':'))
    html = PAGE.replace('__DATA__', data.replace('</', '<\\/'))
    with open(os.path.join(out, 'atlas.html'), 'w', encoding='utf-8') as f:
        f.write(html)


PAGE = r'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VisualPathAtlas</title>
<style>
:root{--bg:#06080d;--panel:#0d111b;--line:#1c2333;--ink:#dfe4ee;--mute:#7d879e;--amber:#f3b35b;--teal:#5fd6c9;
--rose:#ff7a85;--violet:#a58cff;--hit:#7ee0a1}
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:radial-gradient(1200px 700px at 70% -10%,#16203a 0,transparent 60%),
radial-gradient(900px 600px at -10% 20%,#1b1430 0,transparent 55%),var(--bg);color:var(--ink);
font:15px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Inter,sans-serif}
a{color:var(--teal)}
header{padding:56px 6vw 26px}
h1{font-size:clamp(34px,5vw,64px);letter-spacing:-.02em;margin:0;font-weight:700;
background:linear-gradient(90deg,#fff,#f3d39b 40%,#8fe3da);-webkit-background-clip:text;background-clip:text;color:transparent}
.sub{color:var(--mute);font-size:18px;max-width:900px;margin:10px 0 18px}
.chips span{display:inline-block;border:1px solid var(--line);border-radius:99px;padding:3px 11px;margin:0 6px 6px 0;
color:var(--mute);font-size:13px;background:#0b0f18}
.warn{margin:14px 0;padding:12px 16px;border:1px solid #6b3b2a;background:#2a140e;border-radius:10px;color:#ffc2a6}
nav{position:sticky;top:0;z-index:5;background:rgba(6,8,13,.85);backdrop-filter:blur(8px);border-bottom:1px solid var(--line);
padding:8px 6vw;display:flex;gap:18px;flex-wrap:wrap;font-size:14px}
nav a{color:var(--mute);text-decoration:none}nav a:hover{color:var(--ink)}
section{padding:42px 6vw 10px}
h2{font-size:26px;margin:0 0 6px;letter-spacing:-.01em}
.lead{color:var(--mute);max-width:980px;margin:0 0 18px}
.btns{display:flex;gap:6px;flex-wrap:wrap;margin:0 0 14px}
.btns button{background:#0e1320;color:var(--mute);border:1px solid var(--line);border-radius:8px;padding:6px 12px;
cursor:pointer;font:inherit;font-size:13px}
.btns button.on{color:#0b0d12;background:var(--amber);border-color:var(--amber)}
.grid{display:grid;gap:10px;align-items:center}
.rowhead{font-size:13px;color:var(--mute);line-height:1.35}
.rowhead b{display:block;color:var(--ink);font-size:16px;text-transform:capitalize}
.colhead{font-size:12px;color:var(--mute);text-align:center;text-transform:capitalize}
.tile{position:relative;aspect-ratio:1;border-radius:12px;overflow:hidden;background:#0a0d15;
box-shadow:0 8px 30px rgba(0,0,0,.45),0 0 0 1px #1a2131 inset}
.tile img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .55s ease}
.tile img.on{opacity:1}
.tile .lab{position:absolute;left:8px;bottom:6px;font-size:11px;color:#fff;text-shadow:0 1px 3px #000;opacity:.85}
.tile .dot{position:absolute;right:8px;top:8px;width:9px;height:9px;border-radius:9px;background:#3a4258;
box-shadow:0 0 0 2px rgba(0,0,0,.4)}
.tile .dot.hit{background:var(--hit);box-shadow:0 0 10px var(--hit)}
.tile .dot.lost{background:var(--rose)}
.tile .num{position:absolute;right:8px;bottom:6px;font-size:11px;color:#fff;text-shadow:0 1px 3px #000;opacity:.8}
.heat{display:grid;gap:3px;font-size:12px}
.heat .c{height:34px;border-radius:5px;display:flex;align-items:center;justify-content:center;cursor:pointer;
color:#0b0d12;font-weight:600;transition:transform .15s}
.heat .c:hover{transform:scale(1.07)}.heat .c.sel{outline:2px solid #fff}
.heat .h{color:var(--mute);text-align:center}.heat .r{color:var(--ink);text-transform:capitalize}
.heat .read{color:var(--amber)}
.panel{background:rgba(13,17,27,.75);border:1px solid var(--line);border-radius:16px;padding:18px;margin:14px 0}
.depth{display:flex;align-items:center;gap:14px;margin:8px 0 14px;flex-wrap:wrap}
input[type=range]{width:min(560px,70vw);accent-color:var(--amber)}
.big{font-size:22px;font-weight:700;color:var(--amber)}
.mini{font-size:12px;color:var(--mute)}
table{border-collapse:collapse;font-size:13px;width:100%}
th,td{border-bottom:1px solid var(--line);padding:7px 8px;text-align:right;white-space:nowrap}
th{color:var(--mute);font-weight:500}td:first-child,th:first-child{text-align:left;text-transform:capitalize}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:16px}
.card{background:rgba(13,17,27,.8);border:1px solid var(--line);border-radius:16px;padding:12px}
.card.star{border-color:#5b4a26;box-shadow:0 0 24px rgba(243,179,91,.12)}
.card .q{display:grid;grid-template-columns:1fr 1fr;gap:6px;margin:8px 0}
.bar{height:6px;border-radius:6px;background:#1a2131;position:relative;margin:6px 0}
.bar i{position:absolute;left:0;top:0;bottom:0;border-radius:6px;background:linear-gradient(90deg,var(--teal),var(--amber))}
.bar b{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--rose)}
.guess{color:var(--amber);font-size:13px}
.ledger li{margin:4px 0}.ok{color:var(--hit)}.no{color:var(--rose)}
svg text{fill:var(--mute);font-size:11px}
footer{padding:40px 6vw 60px;color:var(--mute);font-size:13px}
</style></head><body>
<header>
<h1>VisualPathAtlas</h1>
<div class="sub">What operations inside a language model do to an imagined world. Each picture below is
<em>a photograph of a thing</em>, with one vector added inside Qwen3-4B after one block. FLUX.2 klein paints whatever Qwen's
states have become. No words are changed.</div>
<div class="chips" id="chips"></div><div id="warn"></div>
</header>
<nav><a href="#table">The table</a><a href="#micro">Microscope</a><a href="#readers">Three readers</a>
<a href="#algebra">Algebra</a><a href="#unnamed">Unnamed operations</a><a href="#prints">Fingerprints</a><a href="#ledger">Ledger</a></nav>

<section id="table"><h2>The table</h2>
<p class="lead">Rows are operations; columns are things the operation never saw while it was measured. Each tile slides
from the clean picture (same noise seed) through gains ½, 1, 1½, 2 at that operation's best block and back. Green dot:
SigLIP says the picture moved toward the operation's words further than 95% of random pushes of the same size,
<em>and</em> still names the thing. Red dot: the thing was lost. Switch to compare with saying the words out loud,
a random push, or the thing's own exact change (the oracle).</p>
<div class="btns" id="tmode"></div><div id="tgrid" class="grid"></div></section>

<section id="micro"><h2>Microscope</h2>
<p class="lead">The same operation added after each block. Amber columns are the blocks FLUX reads (it never sees
anything after the last). <b>Transported</b>: the operation measured at block __SRC__ carried to later blocks through a
linear map fitted only on ordinary phrases. <b>Raw</b>: the block-__SRC__ vector added unchanged at the later block.
Click a cell, or drag the slider to push the operation down through the depth of the model.</p>
<div class="btns" id="hmode"></div><div class="panel"><div id="heat" class="heat"></div></div>
<div class="panel"><div class="depth"><span class="big" id="dlabel"></span><input type="range" id="dslider">
<div class="btns" style="margin:0"><button id="dplay">▶ play</button></div><span class="mini" id="dstat"></span></div>
<div id="dgrid" class="grid"></div></div></section>

<section id="readers"><h2>Three readers</h2>
<p class="lead">FLUX reads Qwen three times: after blocks __READS__. The operation is added at block __SRC__ (before all
three) and the changed state is handed to only one reader; the other two get the clean state. Which reader carries it?</p>
<div class="btns" id="rmode"></div><div id="rgrid" class="grid"></div></section>

<section id="algebra"><h2>Algebra</h2>
<p class="lead">Two operations, two places: A at block __A1__ then B at block __LATE__, the other way round, both together
at __A1__, and both said in words. Both blocks come after FLUX's first reader, so that reader sees neither operation in
either order and the two orders differ only inside Qwen. Does order matter? Then: can an operation be undone further down,
and what does its negative look like? The undo starts at block __SRC__, which FLUX reads directly, so it can only cancel
the two later readers: compare its leftover with "only after __SRC__" in Three readers.</p>
<div class="btns" id="amode"></div><div id="agrid" class="grid"></div><p class="mini" id="astat"></p>
<h3 style="margin-top:34px">Undo and opposite</h3><div class="btns" id="umode"></div><div id="ugrid" class="grid"></div></section>

<section id="unnamed"><h2>Unnamed operations</h2>
<p class="lead">Directions nobody named: the principal axes of how many ordinary modifiers ("rusty", "foggy", "toy"...)
change a thing's state at block __SRC__, each pushed both ways on four things. The score is <b>consistency</b>: do the four
pictures change in the same direction in SigLIP's space? A push that makes one beautiful picture scores nothing; one
that does the same thing to a lighthouse, a bicycle, a piano and a teapot scores high. The red line is the best of 8
random pushes of the same size. The words are SigLIP's guess at what the change looks like, not a name the atlas
gave it.</p>
<div class="panel"><svg id="strip" width="100%" height="90"></svg></div><div id="ucards" class="cards"></div></section>

<section id="prints"><h2>Fingerprints</h2><p class="lead">Every operation, measured the same way. <i>d</i> is SigLIP's
shift toward "&lt;op&gt; &lt;thing&gt;" and away from "&lt;thing&gt;" beyond the clean picture; hit as in the table.</p>
<div class="panel" style="overflow:auto"><table id="ptab"></table></div></section>

<section id="ledger"><h2>Ledger</h2><ul class="ledger" id="led"></ul>
<p>Files: <a href="report.txt">report.txt</a> · <a href="results.json">results.json</a> ·
<a href="ops.npz">ops.npz</a> (the operation library: every vector, its block, provenance) · <a href="gifs/">gifs/</a></p></section>
<footer>VisualPathAtlas · PerceptionLab · part of the <a href="https://github.com/anttiluode/Genealogy">Genealogy</a>.
Measured, not imagined: every picture here was painted by the run that wrote this page.</footer>
<script>
const D=__DATA__;const R=D.res,I=D.items;const OPS=Object.keys(R.ops);
const f=(v,p=3)=>v==null?'–':(+v).toFixed(p);const pc=v=>v==null?'–':Math.round(100*v)+'%';
const q=(o)=>I.filter(it=>Object.entries(o).every(([k,v])=>it[k]===v));const one=o=>q(o)[0];
const base=(x,s)=>one({kind:'base',concept:x,seed:s??R.seeds[0]});
const el=(t,c,h)=>{const e=document.createElement(t);if(c)e.className=c;if(h!=null)e.innerHTML=h;return e};
// ---------------------------------------------------------------- tiles that slide
const TILES=new Set();
function tile(frames,lab,it,num){const t=el('div','tile');const a=el('img'),b=el('img');t.append(a,b);
 frames=frames.filter(Boolean);t._f=frames.map(x=>x.img);t._i=0;t._seq=seqFor(t._f.length);t._k=0;t._l=[a,b];
 a.src=t._f[0];a.className='on';if(t._f.length>1)b.src=t._f[1];
 if(lab)t.append(el('div','lab',lab));
 if(it){const d=el('div','dot'+(it.hit?' hit':(it.keep===false?' lost':'')));t.append(d);
  t.title=`d ${f(it.d)}  change ${f(it.chg)}  ${it.keep===false?'thing lost':'thing kept'}`}
 if(num!=null)t.append(el('div','num',num));TILES.add(t);return t}
function seqFor(n){if(n<=1)return[0];if(n==2)return[0,0,1,1,1];const s=[0,0];for(let i=1;i<n;i++)s.push(i);s.push(n-1,n-1);
 for(let i=n-2;i>0;i--)s.push(i);return s}
function step(){for(const t of TILES){if(!t.isConnected){TILES.delete(t);continue}if(t._f.length<2||!t._vis)continue;
 t._k=(t._k+1)%t._seq.length;const i=t._seq[t._k];if(i===t._i)continue;t._i=i;const[a,b]=t._l;
 const on=a.classList.contains('on')?a:b,off=on===a?b:a;off.onload=()=>{off.classList.add('on');on.classList.remove('on')};
 if(off.getAttribute('src')===t._f[i]&&off.complete)off.onload();else off.src=t._f[i]}}
const io=new IntersectionObserver(es=>es.forEach(e=>e.target._vis=e.isIntersecting));
const _add=TILES.add.bind(TILES);TILES.add=t=>{io.observe(t);return _add(t)};setInterval(step,520);
function buttons(id,opts,cur,cb){const b=document.getElementById(id);b.innerHTML='';opts.forEach(([k,lab])=>{
 const x=el('button',k===cur?'on':'',lab);x.onclick=()=>{[...b.children].forEach(c=>c.classList.remove('on'));x.classList.add('on');cb(k)};b.append(x)})}
// ---------------------------------------------------------------- header
document.getElementById('chips').innerHTML=[R.model,`${R.n_images} pictures`,`${R.minutes} min`,`device ${R.device}`,
 `${R.size}px · ${R.steps} steps`,`FLUX reads after blocks ${R.reads.join(', ')}`,`measured on ${R.fit.join(', ')}`]
 .map(s=>`<span>${s}</span>`).join('');
if(String(R.model).includes('tiny'))document.getElementById('warn').innerHTML='<div class="warn"><b>Plumbing check.</b> '+
 'Random tiny models on a CPU: these pictures and numbers mean nothing. They show that every panel is wired.</div>';
for(const n of document.querySelectorAll('.lead'))n.innerHTML=n.innerHTML.replaceAll('__SRC__',R.src)
 .replaceAll('__LATE__',R.late).replaceAll('__A1__',R.a1).replaceAll('__READS__',R.reads.join(', '));
// ---------------------------------------------------------------- the table
function table(mode){const g=document.getElementById('tgrid');g.innerHTML='';
 g.style.gridTemplateColumns=`150px repeat(${R.test.length},minmax(90px,1fr))`;g.append(el('div'));
 R.test.forEach(x=>g.append(el('div','colhead',x)));
 for(const o of OPS){const r=R.ops[o];const b=r.best;
  const stat={inside:`block ${b} · hit ${pc(r.native.hit)}<br>${r.of_words==null?'':pc(r.of_words)+' of the words\' shift'}`,
   words:`said in words · hit ${pc(r.text.hit)}`,random:`random push · hit ${pc(r.random.hit)}`,oracle:`oracle · hit ${pc(r.oracle.hit)}`}[mode];
  g.append(el('div','rowhead',`<b>${o}</b>${stat}`));
  for(const x of R.test){const c=base(x);let fr,it;
   if(mode=='inside'){it=one({kind:'native',op:o,block:b,concept:x});
    fr=[c,one({kind:'gain',op:o,gain:.5,concept:x}),it,one({kind:'gain',op:o,gain:1.5,concept:x}),one({kind:'gain',op:o,gain:2,concept:x})]}
   else{it=one({kind:{words:'text',random:'random',oracle:'oracle'}[mode],op:o,concept:x});fr=[c,it]}
   g.append(tile(fr,'',it,it?f(it.d,2):null))}}}
buttons('tmode',[['inside','inside Qwen'],['words','said in words'],['random','random push'],['oracle','oracle']],'inside',table);table('inside');
// ---------------------------------------------------------------- microscope
let selOp=OPS[0],selB=R.ops[OPS[0]].best,hmode='d',playing=null;
function cellVal(o,b){const r=R.ops[o];const t=r.transport[String(b)];
 if(hmode=='d')return r.sweep[String(b)].d;if(hmode=='hit')return r.sweep[String(b)].hit;if(hmode=='align')return r.sweep[String(b)].align;
 if(hmode=='trans')return t?t.transported.d:null;if(hmode=='raw')return t?t.raw.d:null}
function color(v,lo,hi){if(v==null)return'#151a26';const x=Math.max(0,Math.min(1,(v-lo)/((hi-lo)||1)));
 const c1=[24,32,52],c2=[95,214,201],c3=[243,179,91];const m=x<.5?[c1,c2,x*2]:[c2,c3,(x-.5)*2];
 return`rgb(${m[0].map((a,i)=>Math.round(a+(m[1][i]-a)*m[2])).join(',')})`}
function heat(){const h=document.getElementById('heat');h.innerHTML='';h.style.gridTemplateColumns=`110px repeat(${R.blocks.length},1fr)`;
 h.append(el('div','h','block →'));R.blocks.forEach(b=>h.append(el('div','h'+(R.reads.includes(b)?' read':''),b+(R.reads.includes(b)?' ◆':''))));
 const vals=OPS.flatMap(o=>R.blocks.map(b=>cellVal(o,b))).filter(v=>v!=null);const lo=Math.min(0,...vals),hi=Math.max(...vals,1e-9);
 for(const o of OPS){h.append(el('div','r',o));for(const b of R.blocks){const v=cellVal(o,b);
  const c=el('div','c'+(o==selOp&&b==selB?' sel':''),v==null?'':(hmode=='hit'?pc(v):f(v,2)));c.style.background=color(v,lo,hi);
  if(R.reads.includes(b))c.style.boxShadow='0 0 0 1px rgba(243,179,91,.45) inset';
  c.onclick=()=>{selOp=o;selB=b;heat();depth()};h.append(c)}}}
function depth(){const s=document.getElementById('dslider');s.min=0;s.max=R.blocks.length-1;s.value=R.blocks.indexOf(selB);
 document.getElementById('dlabel').textContent=`${selOp} · after block ${selB}`;const r=R.ops[selOp];const sw=r.sweep[String(selB)];
 const t=r.transport[String(selB)];
 document.getElementById('dstat').innerHTML=`mean d ${f(sw.d)} · hit ${pc(sw.hit)} · thing kept ${pc(sw.keep)} · deltas agree ${f(sw.align,2)}`+
  (t?` · transported d ${f(t.transported.d)} vs raw ${f(t.raw.d)}`:'');
 const g=document.getElementById('dgrid');g.innerHTML='';g.style.gridTemplateColumns=`110px repeat(${R.test.length},minmax(90px,1fr))`;
 g.append(el('div'));R.test.forEach(x=>g.append(el('div','colhead',x)));
 const row=(lab,kind)=>{g.append(el('div','rowhead',lab));R.test.forEach(x=>{const it=one({kind,op:selOp,block:selB,concept:x});
  g.append(it?tile([base(x),it],'',it,f(it.d,2)):el('div'))})};
 row('<b>native</b>','native');if(t){row('<b>transported</b>from '+R.src,'transported');row('<b>raw</b>from '+R.src,'raw')}}
document.getElementById('dslider').oninput=e=>{selB=R.blocks[+e.target.value];heat();depth()};
document.getElementById('dplay').onclick=e=>{if(playing){clearInterval(playing);playing=null;e.target.textContent='▶ play';return}
 e.target.textContent='❚❚ pause';playing=setInterval(()=>{const i=(R.blocks.indexOf(selB)+1)%R.blocks.length;selB=R.blocks[i];heat();depth()},1600)};
buttons('hmode',[['d','shift toward the words'],['hit','hit rate'],['align','do the deltas agree (in Qwen)'],['trans','transported from '+R.src],['raw','raw from '+R.src]],'d',k=>{hmode=k;heat()});
heat();depth();
// ---------------------------------------------------------------- three readers
function readers(o){const g=document.getElementById('rgrid');g.innerHTML='';g.style.gridTemplateColumns='110px repeat(5,minmax(90px,1fr))';
 g.append(el('div'));['clean','all three',...R.reads.map(r=>'only after '+r)].forEach(s=>g.append(el('div','colhead',s)));
 const st=R.ops[o].streams;
 for(const x of R.sub){g.append(el('div','rowhead',`<b>${x}</b>`));const c=base(x);g.append(tile([c],''));
  const all=one({kind:'native',op:o,block:R.src,concept:x});g.append(tile([c,all],'',all,all?f(all.d,2):null));
  [0,1,2].forEach(k=>{const it=one({kind:'stream',op:o,stream:k,concept:x});g.append(tile([c,it],'',it,it?f(it.d,2):null))})}
 g.append(el('div','rowhead','mean d'));g.append(el('div'));
 Object.values(st).forEach(v=>g.append(el('div','colhead',`<span class="big" style="font-size:16px">${f(v.d)}</span>`)))}
buttons('rmode',OPS.map(o=>[o,o]),OPS[0],readers);readers(OPS[0]);
// ---------------------------------------------------------------- algebra
function algebra(p){const[a,b]=p.split('+');const g=document.getElementById('agrid');g.innerHTML='';
 g.style.gridTemplateColumns='110px repeat(5,minmax(90px,1fr))';g.append(el('div'));
 ['clean',`${a} @${R.a1} → ${b} @${R.late}`,`${b} @${R.a1} → ${a} @${R.late}`,`both @${R.a1}`,'in words'].forEach(s=>g.append(el('div','colhead',s)));
 for(const x of R.sub){g.append(el('div','rowhead',`<b>${x}</b>`));const c=base(x);g.append(tile([c]));
  ['AB','BA','sum','combo_text'].forEach(k=>{const it=one({kind:k,pair:p,concept:x});
   g.append(it?tile([c,it],'',{hit:it.both,keep:it.keep,d:it.da,chg:it.chg},`${f(it.da,2)} / ${f(it.db,2)}`):el('div'))})}
 const v=R.composition[p];document.getElementById('astat').innerHTML=`Both hit: ${a}→${b} ${pc(v.AB.both)}, ${b}→${a} ${pc(v.BA.both)}, together ${pc(v.sum.both)}, words ${pc(v.combo_text.both)}. `+
  `Order gap (how different the two orders look to SigLIP) ${f(v.order_gap)} against a total change of ${f(v.change)}. Numbers on tiles: d toward ${a} / d toward ${b}.`}
buttons('amode',R.pairs.map(p=>[p,p.replace('+',' ∘ ')]),R.pairs[0],algebra);algebra(R.pairs[0]);
function undo(o){const g=document.getElementById('ugrid');g.innerHTML='';g.style.gridTemplateColumns='110px repeat(4,minmax(90px,1fr))';
 g.append(el('div'));['clean',`${o} @${R.src}`,`then −${o} @${R.late} (transported)`,`−${o} @${R.src}: looks like ${R.ops[o].negative.guess.join(', ')}`].forEach(s=>g.append(el('div','colhead',s)));
 for(const x of R.sub){g.append(el('div','rowhead',`<b>${x}</b>`));const c=base(x);g.append(tile([c]));
  const A=one({kind:'native',op:o,block:R.src,concept:x}),U=one({kind:'undo',op:o,concept:x}),N=one({kind:'negative',op:o,concept:x});
  [A,U,N].forEach(it=>g.append(it?tile([c,it],'',it,f(it.chg,2)):el('div')))}
 const u=R.ops[o].undo;g.append(el('div','rowhead','change'));g.append(el('div'));
 g.append(el('div','colhead',f(u.change_alone)));g.append(el('div','colhead',f(u.change_after_undo)));g.append(el('div'))}
buttons('umode',OPS.map(o=>[o,o]),OPS[0],undo);undo(OPS[0]);
// ---------------------------------------------------------------- unnamed
(function(){const U=Object.entries(R.unnamed).sort((a,b)=>b[1].consistency-a[1].consistency);
 const svg=document.getElementById('strip');const W=svg.clientWidth||900,lo=-.2,hi=1;const X=v=>30+(W-60)*(v-lo)/(hi-lo);
 let s=`<line x1="30" x2="${W-30}" y1="50" y2="50" stroke="#2a3246"/>`;
 for(let v=-.2;v<=1.001;v+=.2)s+=`<text x="${X(v)}" y="78" text-anchor="middle">${v.toFixed(1)}</text>`;
 U.forEach(([n,v])=>s+=`<circle cx="${X(v.consistency)}" cy="${v.random?58:42}" r="5" fill="${v.random?'#5a6378':'#f3b35b'}" opacity=".9"><title>${n} ${f(v.consistency)}</title></circle>`);
 Object.entries(R.named_consistency).forEach(([o,v])=>s+=`<line x1="${X(v)}" x2="${X(v)}" y1="22" y2="34" stroke="#5fd6c9" stroke-width="2"><title>${o} ${f(v)}</title></line>`);
 s+=`<line x1="${X(R.unnamed_random_max)}" x2="${X(R.unnamed_random_max)}" y1="18" y2="66" stroke="#ff7a85" stroke-dasharray="3 3"/>`;
 s+=`<text x="30" y="14">amber: unnamed · grey: random · teal ticks: named operations at block ${R.src} · red: best random</text>`;svg.innerHTML=s;
 const box=document.getElementById('ucards');
 for(const[n,v]of U.filter(u=>!u[1].random)){const c=el('div','card'+(v.beats_random?' star':''));
  c.append(el('div','',`<b>${n}</b> <span class="mini">${v.var!=null?'axis '+n.slice(1,-1)+' · '+pc(v.var)+' of modifier variance':''}</span>`));
  const b=el('div','bar');const i=el('i');i.style.width=Math.max(0,v.consistency)*100+'%';const r=el('b');r.style.left=Math.max(0,R.unnamed_random_max)*100+'%';b.append(i,r);c.append(b);
  c.append(el('div','mini',`consistency ${f(v.consistency,2)} · change ${f(v.change,2)} · thing kept ${pc(v.keep)}${v.beats_random?' · <span class="ok">beats every random push</span>':''}`));
  const qd=el('div','q');R.test.slice(0,4).forEach(x=>{const it=one({kind:'unnamed',cand:n,concept:x});if(it)qd.append(tile([base(x),it],x,{keep:it.keep,hit:false,d:null,chg:it.chg}))});
  c.append(qd);c.append(el('div','guess','SigLIP\'s guess: '+v.guess.join(', ')));box.append(c)}})();
// ---------------------------------------------------------------- fingerprints
(function(){const t=document.getElementById('ptab');let h='<tr><th>operation</th><th>best block</th><th>words d</th><th>inside d</th><th>of words</th><th>hit</th><th>hit, new seed</th><th>random hit</th><th>oracle hit</th><th>transported d @'+R.late+'</th><th>raw d @'+R.late+'</th><th>strongest reader</th><th>undo: change</th><th>SigLIP sees</th></tr>';
 for(const o of OPS){const r=R.ops[o];const t2=r.transport[String(R.late)];const st=Object.entries(r.streams).filter(([k])=>k!='all').sort((a,b)=>(b[1].d??-9)-(a[1].d??-9))[0];
  h+=`<tr><td>${o}</td><td>${r.best}</td><td>${f(r.text.d)}</td><td>${f(r.native.d)}</td><td>${r.of_words==null?'–':pc(r.of_words)}</td><td>${pc(r.native.hit)}</td><td>${pc(r.seed2.hit)}</td><td>${pc(r.random.hit)}</td><td>${pc(r.oracle.hit)}</td>`+
   `<td>${t2?f(t2.transported.d):'–'}</td><td>${t2?f(t2.raw.d):'–'}</td><td>${st?st[0]:'–'}</td><td>${f(r.undo.change_alone,2)} → ${f(r.undo.change_after_undo,2)}</td><td style="text-align:left">${r.guess.join(', ')}</td></tr>`}
 t.innerHTML=h})();
// ---------------------------------------------------------------- ledger
document.getElementById('led').innerHTML=[
 ['ok','Operations are measured on '+R.fit.length+' things and every score is on '+R.test.length+' other things.'],
 ['ok','Each operation gets the same-size random push in the space where word states live (top 64 principal directions) at its block; that sets the hit bar (95th percentile).'],
 ['ok','A second noise seed repeats each operation at its best block.'],
 ['no','The best block is chosen on the same test things it is then shown on; the second seed is the fresher check.'],
 ['no','The grader is SigLIP base. A big change can still be meaningless and a small one exactly right: look at the pictures.'],
 ['no','Unnamed gain is fixed at '+f(R.disc_gain,1)+' (1.5 × median operation size); consistency over 4 things is a small sample.'],
 ['no','Edits land on the last word token: for words split into two tokens (lighthouse may be light+house) the first piece is untouched.'],
 ['no','No learned adapter and no sleep yet: this atlas maps what can be done before anything learns to do it.'],
].map(([c,t])=>`<li><span class="${c}">${c=='ok'?'✓':'○'}</span> ${t}</li>`).join('');
</script></body></html>
'''
