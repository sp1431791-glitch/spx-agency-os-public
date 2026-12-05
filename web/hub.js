/* SPX home hub for the front screen: orb, time-of-day brief, gauges, work lanes. All values read from live files; missing = "no data". */
(function(){
var css=`#hub{margin:14px auto;max-width:1100px;padding:0 14px;display:grid;grid-template-columns:minmax(260px,320px) 1fr;gap:14px;align-items:start;background:none}
#hub .hp{border:1px solid rgba(255,255,255,.11);border-radius:14px;padding:12px;background:linear-gradient(180deg,rgba(255,255,255,.06),rgba(255,255,255,.02))}
#hub .orbp{display:flex;background:#04060a !important;flex-direction:column;align-items:center;background:#04060a;border-color:rgba(255,64,52,.25)}
#hub .cap{font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:#8b9ab5;margin-bottom:6px}
#hub h2{margin:0;font-size:20px;font-weight:600;color:#f2f7ff}#hub .sub{font-size:12.5px;color:#9fb0c8;margin-top:4px}
#hub .gs{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}#hub .gz{flex:1;min-width:76px;text-align:center}
#hub .gz svg{width:64px;height:64px}#hub .gz b{display:block;font-size:12px;color:#c4d3e6;font-weight:500}
#hub .ln{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:12px}
#hub .lane h4{margin:0 0 6px;font-size:11.5px;letter-spacing:.1em;text-transform:uppercase;color:#8b9ab5;display:flex;justify-content:space-between}
#hub .it{font-size:12px;color:#c4d3e6;padding:6px 8px;border:1px solid rgba(255,255,255,.09);border-radius:10px;margin-bottom:6px;line-height:1.3}
#hub .it b{color:#f2f7ff;font-weight:600}#hub .em{font-size:12px;color:#6f819c}
@media(max-width:760px){#hub{grid-template-columns:1fr}#hub .ln{grid-template-columns:1fr}}`;
var st=document.createElement('style');st.textContent=css;document.head.appendChild(st);
var m=document.getElementById('hubmount');if(!m)return;
m.innerHTML='<div id="hub"><div class="hp orbp"><div class="cap">Jarvis core</div><div id="hubo"></div><div id="hubl" style="font-size:12.5px;color:#c4d3e6;margin-top:6px">-</div><a href="jarvis_ceo.html" style="display:inline-block;margin-top:10px;font-size:12px;color:#60a5fa;border:1px solid #26314d;border-radius:999px;padding:5px 14px;text-decoration:none">Open Jarvis interface</a></div><div><div class="hp"><div class="cap">Brief</div><h2 id="hubg">-</h2><div class="sub" id="hubs">-</div><div class="gs" id="hubgs"></div></div><div class="ln hp" id="hubln"></div></div></div>';
SPXOrb.mount(document.getElementById('hubo'),{size:240,label:document.getElementById('hubl')});
var E=function(s){return String(s==null?'':s).replace(/[&<>]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;'}[c]})};
function gauge(v,lab,col){var r=26,C=2*Math.PI*r,p=v==null?0:Math.max(0,Math.min(100,v));return '<div class="gz"><svg viewBox="0 0 64 64"><circle cx="32" cy="32" r="'+r+'" fill="none" stroke="rgba(255,255,255,.1)" stroke-width="5"/><circle cx="32" cy="32" r="'+r+'" fill="none" stroke="'+col+'" stroke-width="5" stroke-linecap="round" stroke-dasharray="'+(C*p/100)+' '+C+'" transform="rotate(-90 32 32)"/><text x="32" y="36" text-anchor="middle" font-size="13" fill="#e8edf7" font-family="inherit">'+(v==null?'n/a':Math.round(v)+'%')+'</text></svg><b>'+lab+'</b></div>'}
function J(u){return fetch(u+'?t='+Date.now()).then(function(r){if(!r.ok)throw 0;return r.json()})}
function tick(){Promise.all([J('dashdata.json').catch(function(){return null}),J('tasks.json').catch(function(){return null})]).then(function(a){var D=a[0],T=a[1];var h=new Date().getHours();var gr=h<5?'Good night':h<12?'Good morning':h<17?'Good afternoon':h<21?'Good evening':'Good night';
 document.getElementById('hubg').textContent=gr+', Boss';
 var ts=T&&T.tasks;var cnt=function(s){return ts?ts.filter(function(t){return t.status===s}).length:null};
 var d=cnt('doing'),r=cnt('review'),b=cnt('blocked');
 document.getElementById('hubs').textContent=ts?(new Date().toLocaleDateString(undefined,{weekday:'long',day:'numeric',month:'long'})+'. '+d+' doing, '+r+' outputs waiting for your review, '+b+' blocked. Model output is unverified.'):'tasks: no data';
 var sy=D&&D.sys,sv=D&&D.services,up=sv?sv.filter(function(x){return x.ok}).length:null;
 document.getElementById('hubgs').innerHTML=gauge(sy?sy.cpu:null,'CPU','#5eead4')+gauge(sy?sy.ram:null,'RAM','#fbbf24')+gauge(sy?sy.disk:null,'Disk','#5eead4')+gauge(sv?100*up/sv.length:null,'Checks ok '+(sv?up+'/'+sv.length:''),'#4ade80');
 function lane(n,s,lim){var l=ts?ts.filter(function(t){return t.status===s}).sort(function(x,y){return String(y.finished||y.started||'').localeCompare(String(x.finished||x.started||''))}).slice(0,lim):null;return '<div class="lane"><h4><span>'+n+'</span><span>'+(ts?ts.filter(function(t){return t.status===s}).length:'-')+'</span></h4>'+(l?(l.length?l.map(function(t){return '<div class="it"><b>#'+t.id+'</b> '+E(t.role)+'<br>'+E((t.title||'').slice(0,70))+'</div>'}).join(''):'<div class="em">none</div>'):'<div class="em">no data</div>')+'</div>'}
 document.getElementById('hubln').innerHTML=lane('Doing','doing',4)+lane('Waiting for owner','review',4)+lane('Blocked','blocked',4)})}
tick();setInterval(tick,15000);
})();
