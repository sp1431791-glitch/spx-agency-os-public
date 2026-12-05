/* Shared bottom bar + full menu + footer for every SPX page. True black + silver, text only, no emoji. 390px first. */
(function(){
if(window.__spxnav)return;window.__spxnav=1;
var G=[["Home",[["Dashboard","index.html"],["Command","command.html"],["Shell","shell.html"],["Summary","summary.html"],["Scorecard","scorecard.html"],["Review drafts","/review"]]],
["Agency",[["Agents","agents.html"],["Office","office.html"],["Floor 2D","building.html"],["Floor 3D","building3d.html"],["Campus 3D","campus3d.html"],["Meeting","meeting.html"],["Flow","flow.html"],["Brain","brain.html"]]],
["Places",[["Map","map.html"],["India city map","city/map.html"]]],
["Work",[["Connections","connections.html"],["Connect","connect.html"],["Astryx connectors","astryx_connectors.html"],["Upgrades","upgrades.html"],["Router","router.html"],["History","history.html"],["Activity","activity.html"],["Learn","learn.html"],["Council","council.html"],["Galaxy","galaxy.html"]]],
["Talk",[["Voice","voice.html"],["Chat","chat.html"],["Orb","orb.html"]]]];
var cur=(location.pathname.split("/").pop()||"index.html");
var css="#spxb{position:fixed;left:0;right:0;bottom:0;z-index:99999;display:flex;background:#000;border-top:1px solid #2a2a2a;font:13px system-ui,sans-serif}#spxb a,#spxb button{flex:1;min-height:48px;display:flex;align-items:center;justify-content:center;color:#b8b8b8;background:#000;border:0;border-left:1px solid #1a1a1a;text-decoration:none;font:inherit;cursor:pointer}#spxb a:first-child{border-left:0}#spxb .on{color:#fff;box-shadow:inset 0 -2px #c0c0c0}#spxm{position:fixed;inset:0;z-index:99998;background:#000;overflow:auto;padding:16px 16px 80px;display:none;color:#e6e6e6;font:14px system-ui,sans-serif}#spxm h3{margin:18px 0 8px;font-size:11px;letter-spacing:.14em;text-transform:uppercase;color:#8a8a8a;font-weight:600}#spxm a{display:block;padding:14px 12px;margin:0 0 6px;border:1px solid #262626;border-radius:10px;color:#e6e6e6;text-decoration:none;background:#0a0a0a}#spxm a.on{border-color:#c0c0c0;color:#fff}#spxf{margin:24px 0 8px;padding:12px;border-top:1px solid #222;color:#7a7a7a;font:12px system-ui,sans-serif;text-align:center}body{padding-bottom:56px}";
var st=document.createElement("style");st.textContent=css;document.head.appendChild(st);
var m=document.createElement("div");m.id="spxm";
m.innerHTML='<div style="display:flex;justify-content:space-between;align-items:center"><b style="font-size:16px;color:#fff">SPX Agency, all pages</b><button id="spxx" style="background:#000;color:#fff;border:1px solid #333;border-radius:8px;padding:10px 16px;font:inherit">Close</button></div>'+G.map(function(g){return "<h3>"+g[0]+"</h3>"+g[1].map(function(p){return '<a href="'+p[1]+'"'+(p[1]===cur?' class="on"':'')+">"+p[0]+"</a>"}).join("")}).join("")+'<div id="spxf2" style="margin-top:20px;color:#777;font-size:12px">Draft and dry-run only. Nothing is sent to anyone without owner approval.</div>';
document.body.appendChild(m);
var b=document.createElement("div");b.id="spxb";
function t(l,h){return '<a href="'+h+'"'+(h===cur?' class="on"':'')+">"+l+"</a>"}
b.innerHTML=t("Home","index.html")+t("Agents","agents.html")+t("Map","map.html")+t("Scorecard","scorecard.html")+'<button id="spxo">Menu</button>';
document.body.appendChild(b);
document.getElementById("spxo").onclick=function(){m.style.display="block"};document.getElementById("spxx").onclick=function(){m.style.display="none"};
var f=document.createElement("div");f.id="spxf";f.textContent="SPX Agency | free tools only | all outward actions need owner approval | pages: "+G.reduce(function(n,g){return n+g[1].length},0);
document.body.appendChild(f);
})();
