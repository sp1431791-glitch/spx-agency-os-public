#!/usr/bin/env python3
"""Local app scaffolder (browser web app, no network, no LLM). Plan/map first, then files.
Usage: python3 scaffold.py "AppName | item name | field1,field2,field3 | theme" OUTDIR
Writes plan.md, map.json, index.html, app.js, style.css, README.md. Data is saved in the browser (localStorage) only.
It is a starter CRUD app: add, edit, delete, search, export CSV. Nothing is invented beyond the names you pass in."""
import html, json, os, sys, time, re
sys.path.insert(0, os.path.dirname(__file__))
from sitegen import THEMES
def parse(spec):
    p = [x.strip() for x in spec.split("|")]
    while len(p) < 4: p.append("")
    f = [re.sub(r"[^A-Za-z0-9 ]", "", x).strip() for x in p[2].split(",")]
    return dict(name=p[0] or "My App", item=p[1] or "Item", fields=[x for x in f if x][:8] or ["Name", "Notes"], theme=p[3] or "indigo")
def build(outdir, name, item, fields, theme="indigo"):
    a, b, bg, fg = THEMES.get(theme, THEMES["indigo"])[:4]; e = html.escape
    os.makedirs(outdir, exist_ok=True)
    amap = {"app": name, "entity": item, "fields": fields, "screens": ["list + search", "add/edit form", "export CSV"], "storage": "browser localStorage (no server)", "files": ["index.html", "app.js", "style.css", "README.md"]}
    w = lambda n, s: open(os.path.join(outdir, n), "w").write(s)
    w("map.json", json.dumps(amap, indent=1))
    w("plan.md", "# Plan: %s\n\n1. Entity: **%s** with fields: %s\n2. Screens: list with search, add/edit form, CSV export\n3. Storage: localStorage in the browser, no server, no accounts\n4. Not included: login, sync between devices, payments, backend. Add them as separate tasks.\n" % (name, item, ", ".join(fields)))
    w("README.md", "# %s\nStarter app generated locally by scaffold.py. Open index.html in a browser.\nData stays in this browser only. Not tested on real users.\n" % name)
    w("style.css", ":root{--a:%s;--b:%s}*{box-sizing:border-box}body{margin:0;font-family:system-ui,sans-serif;background:%s;color:%s}.w{max-width:900px;margin:auto;padding:20px}h1{background:linear-gradient(135deg,var(--a),var(--b));-webkit-background-clip:text;color:transparent}input,button{padding:10px 12px;border-radius:10px;border:1px solid #88888844;background:#88888818;color:inherit;font:inherit}button{color:#fff}button{background:linear-gradient(135deg,var(--a),var(--b));border:0;cursor:pointer}form{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:14px 0}.row{display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:12px;border:1px solid #88888833;border-radius:12px;margin:8px 0;background:#88888812}.row small{opacity:.7}@media(max-width:480px){.w{padding:12px}}\n" % (a, b, bg, fg))
    w("index.html", '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>%s</title><link rel="stylesheet" href="style.css"></head><body><div class="w"><h1>%s</h1><input id="q" placeholder="Search %s" style="width:100%%"><form id="f"></form><div id="l"></div><button id="x">Export CSV</button></div><script src="app.js"></script></body></html>' % (e(name), e(name), e(item)))
    w("app.js", "const F=%s,K='scaffold:'+%s;let D=JSON.parse(localStorage.getItem(K)||'[]'),E=-1;const $=i=>document.getElementById(i);\nconst f=$('f');f.innerHTML=F.map((x,i)=>'<input name=\"'+i+'\" placeholder=\"'+x.replace(/[<>\"&]/g,'')+'\">').join('')+'<button>Save</button>';\nfunction save(){localStorage.setItem(K,JSON.stringify(D));draw()}\nf.onsubmit=ev=>{ev.preventDefault();const r=[...f.querySelectorAll('input')].map(i=>i.value);if(!r.some(Boolean))return;E<0?D.push(r):D[E]=r;E=-1;f.reset();save()};\nfunction draw(){const q=$('q').value.toLowerCase();$('l').innerHTML='';D.forEach((r,i)=>{if(q&&!r.join(' ').toLowerCase().includes(q))return;const d=document.createElement('div');d.className='row';const s=document.createElement('span');s.textContent=r.join(' | ');const b=document.createElement('span');[['Edit',()=>{E=i;[...f.querySelectorAll('input')].forEach((n,j)=>n.value=r[j]||'')}],['Delete',()=>{D.splice(i,1);save()}]].forEach(([t,fn])=>{const x=document.createElement('button');x.textContent=t;x.onclick=fn;b.append(x,' ')});d.append(s,b);$('l').append(d)})}\n$('q').oninput=draw;$('x').onclick=()=>{const c=[F,...D].map(r=>r.map(v=>'\"'+String(v).replace(/\"/g,'\"\"')+'\"').join(',')).join('\\n');const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([c],{type:'text/csv'}));a.download='export.csv';a.click()};draw();\n" % (json.dumps(fields), json.dumps(name)))
    return amap
if __name__ == "__main__":
    t = time.time(); build(sys.argv[2] if len(sys.argv) > 2 else "scaffold_out", **parse(sys.argv[1]))
    sys.stderr.write("scaffolded in %.1f ms\n" % ((time.time() - t) * 1000))
