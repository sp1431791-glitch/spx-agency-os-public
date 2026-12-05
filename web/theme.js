/* SPX theme presets: own colour choices, saved in this browser only (localStorage). */
(function(){
var P={
 spx:{n:'Jarvis Navy and Cyan',bg:'#04101f',bg2:'#06182c',p:'#08162a',p2:'#0a1d36',b:'#12425a',t:'#d7e9f7',d:'#7f9db5',acc:'#22d3ee',acc2:'#38bdf8',grad:'radial-gradient(1000px 600px at 50% 20%,#0a2a48,#04101f 70%)'},
 jet:{n:'Jet and Cerulean',bg:'#0b0b0c',bg2:'#111214',p:'#17181a',p2:'#101113',b:'#2d3035',t:'#eceef1',d:'#9aa1ab',acc:'#38a0e8',acc2:'#8fd0f7',grad:'radial-gradient(1200px 600px at 50% -10%,#16222c,#0b0b0c 60%)'},
 silver:{n:'Ice Silver, Aubergine, Marigold',bg:'#e8ebf0',bg2:'#f4f6f9',p:'#f8f9fb',p2:'#eceff3',b:'#c5cbd5',t:'#241a2c',d:'#5d5668',acc:'#6a2d63',acc2:'#e0a100',grad:'linear-gradient(180deg,#f3f5f8,#e3e7ed)'},
 mocha:{n:'Mocha, Platinum, Lavender',bg:'#241c18',bg2:'#2d241f',p:'#352a24',p2:'#2b221d',b:'#53443b',t:'#eee8e3',d:'#b5a9a0',acc:'#c8b6ee',acc2:'#dcdde0',grad:'radial-gradient(1200px 600px at 50% -10%,#3b2d26,#241c18 60%)'}
};
var q=(location.search.match(/[?&]theme=(\w+)/)||[])[1];P={obsidian:{n:'Obsidian and Electric Blue',bg:'#070b14',bg2:'#0d1322',p:'#111a2e',p2:'#16213a',b:'#26314d',t:'#e8edf7',d:'#8b9ab5',acc:'#3b82f6',acc2:'#60a5fa',grad:'none'}};var cur='obsidian';if(!P[cur])cur='spx';
function apply(k){var c=P[k],r=document.documentElement.style,m={'--bg':c.bg,'--bg2':c.bg2,'--p':c.p,'--b':c.b,'--t':c.t,'--d':c.d,'--teal':c.acc,'--card':c.p,'--card2':c.p2,'--edge':c.b,'--txt':c.t,'--dim':c.d,'--acc':c.acc,'--acc2':c.acc2};
for(var v in m)r.setProperty(v,m[v]);
var s=document.getElementById('spx-theme-css');if(!s){s=document.createElement('style');s.id='spx-theme-css';document.head.appendChild(s)}
s.textContent='body{background:'+c.grad+' !important;background-color:'+c.bg+' !important;color:'+c.t+' !important}nav a,button,select,input,textarea{background:'+c.p2+' !important;color:'+c.t+' !important;border-color:'+c.b+' !important}nav a.on,button.on{color:'+c.acc+' !important;border-color:'+c.acc+' !important}h1 b{color:'+c.acc+' !important}.kv,.item,.row,.role{border-color:'+c.b+' !important}.dep,.st,.db,.b{background:'+c.p2+' !important}#spxth{position:fixed;right:10px;bottom:10px;z-index:99;font-size:12px;padding:6px 8px;border-radius:8px;opacity:.92}';
cur=k;localStorage.setItem('spx_theme',k)}
apply(cur);
document.addEventListener('DOMContentLoaded',function(){var s=document.createElement('select');s.id='spxth';s.title='Colour theme';s.setAttribute('aria-label','Colour theme');
for(var k in P){var o=document.createElement('option');o.value=k;o.textContent=P[k].n;if(k===cur)o.selected=true;s.appendChild(o)}
});  /* theme picker removed 2026-12-02: one true-black theme (owner design rules) */
})();
