#pragma once
#include <pgmspace.h>

static const char INDEX_HTML[] PROGMEM = R"rawliteral(<!doctype html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ESP32 DMX</title>
<style>
:root{color-scheme:dark}
body{font:15px system-ui;margin:0;background:#111;color:#eee}
header{padding:12px 14px;background:#1c1c1c;display:flex;gap:8px;flex-wrap:wrap;align-items:center}
select,input,button{font:inherit;padding:8px 10px;border-radius:8px;border:1px solid #444;background:#262626;color:#eee}
button{cursor:pointer}button.d{background:#7a1f1f}
main{padding:10px 14px}
.row{display:grid;grid-template-columns:52px 1fr 44px;gap:10px;align-items:center;padding:5px 0}
.row input{width:100%;padding:0}
.v{text-align:right;font-variant-numeric:tabular-nums}
#st{font-size:12px;color:#999;padding:0 14px 14px}
nav{display:flex;gap:6px;padding:8px 14px;background:#161616}
nav button.on{background:#2d4f8a}
textarea{width:100%;box-sizing:border-box;height:260px;font:12px ui-monospace,monospace;background:#1a1a1a;color:#eee;border:1px solid #444;border-radius:8px;padding:8px}
.bar{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:8px 0}
#sch .e{display:grid;grid-template-columns:auto 1fr;gap:6px;margin:6px 0;padding:8px;background:#1a1a1a;border-radius:8px}
.hide{display:none}
</style></head><body>
<header>
 <select id="u"></select>
 <button id="prev">&lt;</button><span id="rng"></span><button id="next">&gt;</button>
 <button id="bo" class="d">Blackout</button>
 <input id="k" type="password" placeholder="API key" size="10">
</header>
<nav><button id="t1" class="on">Faders</button><button id="t2">Programmes</button></nav>
<main id="m"></main>
<main id="pg" class="hide">
 <div class="bar">
  <select id="pl"></select><button id="pload">Load</button><button id="pnew">New</button>
  <button id="prun">Run</button><button id="pstop" class="d">Stop</button>
 </div>
 <div class="bar"><input id="pn" placeholder="name (A-Z a-z 0-9 _ -)" size="18"><button id="psave">Save</button><button id="pdel" class="d">Delete</button>
  <button id="pexp">Export</button><label><input type="file" id="pimp" accept=".json" style="display:none"><button onclick="document.getElementById('pimp').click()">Import</button></label></div>
 <textarea id="pj" spellcheck="false"></textarea>
 <div id="ps" style="font-size:12px;color:#9c9;margin:6px 0"></div>
 <h3>Schedule <small id="clk" style="font-weight:normal;color:#999"></small></h3>
 <div id="sch"></div>
 <div class="bar"><button id="sadd">Add entry</button><button id="ssave">Save schedule</button></div>
</main>
<div id="st"></div>
<script>
const $=s=>document.querySelector(s);
let U=0,base=1,N=2,vals=new Array(513).fill(0),pend={};
const hdr=()=>{const h={'Content-Type':'application/json'},k=localStorage.getItem('k');if(k)h['X-API-Key']=k;return h};
async function api(p,m='GET',b){const r=await fetch('/api/'+p,{method:m,headers:hdr(),body:b?JSON.stringify(b):undefined});if(!r.ok)throw new Error(r.status);return r.json()}
function draw(){
 $('#rng').textContent=base+'-'+(base+15);
 $('#m').innerHTML='';
 for(let c=base;c<base+16&&c<=512;c++){
  const r=document.createElement('div');r.className='row';
  r.innerHTML='<span>Ch '+c+'</span><input type="range" min="0" max="255" value="'+vals[c]+'"><span class="v">'+vals[c]+'</span>';
  const s=r.querySelector('input'),v=r.querySelector('.v');
  s.oninput=()=>{vals[c]=+s.value;v.textContent=s.value;pend[c]=+s.value};
  $('#m').appendChild(r);
 }
}
async function load(){
 try{const d=await api('universes/'+U);d.channels.forEach((v,i)=>vals[i+1]=v);draw();$('#st').textContent=''}
 catch(e){$('#st').textContent='Error '+e.message+' (API key?)'}
}
setInterval(async()=>{
 const k=Object.keys(pend);if(!k.length)return;
 const values=pend;pend={};
 try{await api('universes/'+U,'POST',{values})}catch(e){$('#st').textContent='Error '+e.message}
},60);
/* ---- programmes ---- */
const DAYS=['mon','tue','wed','thu','fri','sat','sun'];
const NEWP={name:'New programme',loop:false,duration:10000,onEnd:'blackout',steps:[{t:0,do:'set',u:0,ch:{1:255,2:0,3:0}},{t:5000,do:'fade',u:0,ch:{1:0,3:255},ms:2000}]};
function tab(n){$('#m').classList.toggle('hide',n!=1);$('#pg').classList.toggle('hide',n!=2);$('#t1').classList.toggle('on',n==1);$('#t2').classList.toggle('on',n==2);if(n==2)plist()}
const say=(t,bad)=>{$('#ps').style.color=bad?'#e88':'#9c9';$('#ps').textContent=t};
async function plist(){
 try{const d=await api('programmes');$('#pl').innerHTML='';d.programmes.forEach(p=>$('#pl').add(new Option(p.name+' ('+p.bytes+' B)',p.name)));
  say('Free flash: '+d.fs_free+' B');
  const s=await api('schedule');renderSched(s.entries||[]);}catch(e){say('Error '+e.message+' (API key?)',1)}
}
async function pcall(path,m,b){const r=await fetch('/api/'+path,{method:m,headers:hdr(),body:b}),j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.error||r.status);return j}
$('#t1').onclick=()=>tab(1);$('#t2').onclick=()=>tab(2);
$('#pnew').onclick=()=>{$('#pj').value=JSON.stringify(NEWP,null,1);$('#pn').value='new-programme'};
$('#pload').onclick=async()=>{const n=$('#pl').value;if(!n)return;try{const r=await fetch('/api/programmes/'+n,{headers:hdr()});if(!r.ok)throw new Error(r.status);$('#pj').value=JSON.stringify(await r.json(),null,1);$('#pn').value=n;say('Loaded '+n)}catch(e){say(e.message,1)}};
$('#psave').onclick=async()=>{const n=$('#pn').value.trim();try{JSON.parse($('#pj').value)}catch(e){return say('JSON error: '+e.message,1)}
 try{const j=await pcall('programmes/'+n,'PUT',$('#pj').value);say('Saved '+n+' ('+j.steps+' steps, '+j.duration_ms+' ms)');plist()}catch(e){say(e.message,1)}};
$('#pdel').onclick=async()=>{const n=$('#pl').value;if(!n||!confirm('Delete '+n+'?'))return;try{await pcall('programmes/'+n,'DELETE');say('Deleted '+n);plist()}catch(e){say(e.message,1)}};
$('#prun').onclick=async()=>{const n=$('#pl').value;if(!n)return;try{await pcall('programmes/'+n+'/run','POST');say('Running '+n)}catch(e){say(e.message,1)}};
$('#pstop').onclick=async()=>{try{await pcall('programmes/stop','POST');say('Stopped, blacked out')}catch(e){say(e.message,1)}};
$('#pexp').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([$('#pj').value],{type:'application/json'}));a.download=($('#pn').value||'programme')+'.json';a.click()};
$('#pimp').onchange=async e=>{const f=e.target.files[0];if(!f)return;$('#pj').value=await f.text();$('#pn').value=f.name.replace(/\.json$/,'').replace(/[^A-Za-z0-9_-]/g,'-').slice(0,32)};
function renderSched(list){
 $('#sch').innerHTML='';
 list.forEach(en=>{
  const d=document.createElement('div');d.className='e';
  const days=en.days||DAYS;
  d.innerHTML='<label>Enabled</label><input type="checkbox" class="en" '+(en.enabled!==false?'checked':'')+'>'+
   '<label>Action</label><select class="ac"><option>run</option><option>stop</option><option>blackout</option></select>'+
   '<label>Programme</label><input class="pr" value="'+(en.programme||'')+'">'+
   '<label>Time</label><input class="tm" type="time" value="'+(en.time||'20:00')+'">'+
   '<label>Days</label><span>'+DAYS.map(x=>'<label><input type="checkbox" class="dy" value="'+x+'" '+(days.includes(x)?'checked':'')+'>'+x+'</label> ').join('')+'</span>'+
   '<span></span><button class="d rm">Remove</button>';
  d.querySelector('.ac').value=en.action||'run';d.dataset.id=en.id||'';
  d.querySelector('.rm').onclick=()=>d.remove();
  $('#sch').appendChild(d);
 });
}
$('#sadd').onclick=()=>{const cur=collectSched();cur.push({action:'run',programme:$('#pl').value||'',time:'20:00'});renderSched(cur)};
function collectSched(){return [...document.querySelectorAll('#sch .e')].map((d,i)=>({id:d.dataset.id||('s'+Date.now().toString(36)+i),enabled:d.querySelector('.en').checked,action:d.querySelector('.ac').value,programme:d.querySelector('.pr').value,time:d.querySelector('.tm').value,days:[...d.querySelectorAll('.dy:checked')].map(x=>x.value)}))}
$('#ssave').onclick=async()=>{try{const j=await pcall('schedule','PUT',JSON.stringify({entries:collectSched()}));say('Schedule saved ('+j.entries+' entries)')}catch(e){say(e.message,1)}};
setInterval(async()=>{if($('#pg').classList.contains('hide'))return;try{const t=await api('time');$('#clk').textContent=t.synced?('clock '+t.local):'clock not synced (needs WiFi/NTP)'}catch(e){}},5000);

(async()=>{
 $('#k').value=localStorage.getItem('k')||'';
 $('#k').onchange=e=>{localStorage.setItem('k',e.target.value);load()};
 try{const l=await api('universes');N=l.length}catch(e){}
 for(let i=0;i<N;i++)$('#u').add(new Option('Universe '+i,i));
 $('#u').onchange=e=>{U=+e.target.value;base=1;load()};
 $('#prev').onclick=()=>{base=Math.max(1,base-16);draw()};
 $('#next').onclick=()=>{base=Math.min(497,base+16);draw()};
 $('#bo').onclick=async()=>{await api('universes/'+U+'/blackout','POST');vals.fill(0);draw()};
 load();
})();
</script></body></html>)rawliteral";
