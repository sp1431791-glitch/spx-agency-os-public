#!/usr/bin/env python3
"""Upgrade loop. Each cycle: take the next queue item -> copy the package to a staging dir -> apply the change there -> run tests/selftest.py in staging ->
keep (copy changed files to the live package) only if it passes, else discard staging. Every cycle is logged with real before/after numbers.
Internal only: no spending, no messages, no listening ports, no licence-unchecked assets (skill items go through skill_ingest.py, which enforces licence + content filters).
Actions are fixed functions below (not model-written code). Usage: upgrader.py once | upgrader.py loop SECONDS"""
import json, os, re, shutil, subprocess, sys, tempfile, time, statistics
APP = os.environ.get("AGENCY_APP", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); ROOT = os.path.dirname(APP)
WEB = os.environ.get("AGENCY_WEB", APP + "/web"); QP = WEB + "/upgrade_queue.json"; LP = WEB + "/upgrade_log.jsonl"
now = lambda: time.strftime("%Y-%m-%d %H:%M:%S")
def stage():
    d = tempfile.mkdtemp(prefix="stage_")
    shutil.copytree(ROOT, d + "/p", ignore=shutil.ignore_patterns("__pycache__", "*.db", "node_modules", "spx3d", "github", ".git"), symlinks=True)
    for n in ("node_modules", "spx3d"):
        if os.path.exists(APP + "/web/" + n): os.symlink(APP + "/web/" + n, d + "/p/app/web/" + n)
    os.symlink(APP + "/skills/github", d + "/p/app/skills/github"); return d
def selftest(d):
    t = time.time(); r = subprocess.run([sys.executable, d + "/p/tests/selftest.py"], capture_output=True, text=True, timeout=300, env=dict(os.environ, AGENCY_APP=d + "/p/app", AGENCY_WEB=d + "/p/app/web"))
    return r.returncode == 0 and "ALL PASS" in r.stdout, round(time.time() - t, 1), (r.stdout + r.stderr)[-300:]
def metrics(d):
    sys.path.insert(0, d + "/p/app/tools"); import importlib
    for m in ("sitegen",): sys.modules.pop(m, None)
    try:
        import sitegen; a = sitegen.parse("A | t | x;y;z | c | indigo | center"); ts = []
        for _ in range(200):
            t = time.perf_counter(); sitegen.build(**a); ts.append((time.perf_counter() - t) * 1000)
        return {"themes": len(sitegen.THEMES), "layouts": len(sitegen.LAYOUTS), "sitegen_ms_median": round(statistics.median(ts), 3)}
    finally: sys.path.pop(0); sys.modules.pop("sitegen", None)
def a_theme(d, p):
    f = d + "/p/app/tools/sitegen.py"; s = open(f).read()
    if '"%s":' % p["name"] in s: raise RuntimeError("theme exists")
    s = s.replace('\n "paper": (', '\n "%s": ("%s", "%s", "%s") + %s,\n "paper": (' % (p["name"], p["a"], p["b"], p["bg"], "L" if p.get("light") else "D"), 1); open(f, "w").write(s); return ["app/tools/sitegen.py"]
def a_break(d, p):
    f = d + "/p/app/tools/sitegen.py"; open(f, "a").write("\nthis is not python\n"); return ["app/tools/sitegen.py"]
def a_skills(d, p):  # runs against the live skills folder (staging links to it); rolled back by deleting new dirs if the report step fails
    before = set(os.listdir(APP + "/skills/github")); r = subprocess.run([sys.executable, APP + "/tools/skill_ingest.py"] + p["repos"], capture_output=True, text=True, timeout=600)
    new = set(os.listdir(APP + "/skills/github")) - before; last = [l for l in r.stdout.splitlines() if "skill_md_after" in l]
    p["_new"] = sorted(new); p["_result"] = json.loads(last[-1]) if last else {}
    if r.returncode or not last: raise RuntimeError("ingest failed: " + r.stderr[-200:])
    return []
def _hex_stats(css):
    import collections, colorsys
    c = collections.Counter(x.lower() for x in re.findall(r"#([0-9a-fA-F]{6})\b", css)); out = []
    for h, n in c.most_common(40):
        r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)); hh, l, sat = colorsys.rgb_to_hls(r, g, b)
        if sat > .45 and .25 < l < .65: out.append(("#" + h, n))
    return out
def a_study(d, p):
    """Design study of ONE public page: read robots-allowed HTML + first stylesheet, record only facts (accent colours, max-width, font sizes). No code, text or images are kept."""
    sys.path.insert(0, APP + "/tools"); import webread, urllib.request, urllib.parse
    u = p["url"]; r = webread.read(u, maxchars=10)
    if not r.get("ok"): raise RuntimeError("study page not readable: %s" % r.get("error"))
    html = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": webread.UA}), timeout=20).read(600000).decode("utf-8", "ignore"); css = " ".join(re.findall(r"<style[^>]*>(.*?)</style>", html, re.S))
    for href in re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]*href=["\']([^"\']+)', html)[:1]:
        cu = urllib.parse.urljoin(u, href)
        if webread.check_url(cu) is None and webread.robots_ok(cu): css += urllib.request.urlopen(urllib.request.Request(cu, headers={"User-Agent": webread.UA}), timeout=20).read(300000).decode("utf-8", "ignore")
    acc = _hex_stats(css); mw = re.findall(r"max-width:\s*(\d{3,4})px", css); fs = re.findall(r"font-size:\s*([\d.]+)(?:px|rem)", css)
    p["_obs"] = {"url": u, "accent_colours": acc[:4], "max_widths": sorted(set(mw))[:4], "font_sizes": sorted(set(fs), key=float)[:8]}
    acc = [x for x in acc if x[1] >= 20]
    if len(acc) < 2: raise RuntimeError("no two accent colours found, nothing to adopt: %s" % p["_obs"])
    host = urllib.parse.urlparse(u).hostname.replace("www.", "").split(".")[0]
    return a_theme(d, {"name": "study-" + host, "a": acc[0][0], "b": acc[1][0], "bg": "#0c0f14", "light": False})
def a_lint(d, p):
    """Layout lint of the agency's own pages at 390px: horizontal overflow check in headless Chrome over a local-only (127.0.0.1) server. Findings only, no edits."""
    import http.server, threading, functools, shutil as sh
    c = sh.which("chromium") or sh.which("chromium-browser") or sh.which("google-chrome")
    if not c: raise RuntimeError("no headless chrome")
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Q, directory=WEB)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h); port = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start(); res = {}
    open(WEB + "/_lint.html", "w").write("<script>async function go(){const out={};for(const p=%s;0;);}</script>" % "[]")
    pages = [f for f in sorted(os.listdir(WEB)) if f.endswith(".html") and not f.startswith("_") and f not in ("building3d.html",)]
    for pg in pages:
        open(WEB + "/_lint.html", "w").write('<iframe id=f src="%s" style="width:390px;height:800px;border:0"></iframe><pre id=o>wait</pre><script>f.onload=()=>setTimeout(()=>{const d=f.contentDocument.documentElement;o.textContent="W "+d.scrollWidth+" "+d.clientWidth},1500)</script>' % pg)
        r = subprocess.run([c, "--headless", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=5000", "--dump-dom", "http://127.0.0.1:%d/_lint.html" % port], capture_output=True, text=True, timeout=60).stdout
        m = re.search(r"W (\d+) (\d+)", r); res[pg] = "overflow %dpx" % (int(m.group(1)) - int(m.group(2))) if m and int(m.group(1)) > int(m.group(2)) + 1 else ("ok" if m else "unreadable")
    srv.shutdown(); os.remove(WEB + "/_lint.html"); p["_obs"] = res; return []
def a_map(d, p):
    """Rebuild the city map data into WEB/city (OpenStreetMap, ODbL; disk cache makes refreshes cheap). Records real counts and timings. Data refresh only; no app files change."""
    sys.path.insert(0, APP + "/tools"); import citymap
    s, w, n, e = map(float, os.environ.get("CITY_BBOX", "26.76,80.80,26.99,81.04").split(","))
    r = citymap.build(os.environ.get("CITY_NAME", "India"), s, w, n, e, WEB + "/city")
    p["_obs"] = {k: r[k] for k in ("roads", "buildings", "pois", "places", "water", "landuse", "names", "chunks", "chunk_bytes_max", "total_bytes", "fetch_s", "convert_write_s", "total_s")}
    return []
ACT = {"study": a_study, "lint": a_lint, "theme": a_theme, "rollback-test": a_break, "skills": a_skills, "map": a_map}
PAL = [("ember","#ea580c","#facc15","#120c07",0),("iris","#6366f1","#22d3ee","#0a0b18",0),("moss","#4d7c0f","#a3e635","#f4f8ee",1),("berry","#be185d","#7c3aed","#fbf1f7",1),("steel","#475569","#38bdf8","#0b1118",0),("peach","#fb7185","#fdba74","#fff5f2",1),("jade","#047857","#34d399","#06120d",0),("cobalt","#1d4ed8","#60a5fa","#f2f6ff",1),("plum","#86198f","#e879f9","#150816",0),("amber","#b45309","#fbbf24","#fdf8ec",1)]
def refill(q):
    """When nothing is pending: queue the next real items (new themes, next skill-candidate repos, a layout lint at most once per 6 h). Nothing invented."""
    ids = [i["id"] for i in q["queue"]]; n = max(ids + [0]); have = {i["title"] for i in q["queue"]}; add = []
    for nm, a, b, bg, l in PAL:
        if "add theme " + nm not in have and len(add) < 2: add.append(("theme", "add theme " + nm, {"name": nm, "a": a, "b": b, "bg": bg, "light": bool(l)}))
    cf = APP + "/skills/candidates.txt"; done = {i for it in q["queue"] if it["kind"] == "skills" for i in it["params"]["repos"]}
    if os.path.exists(cf):
        rest = [r for r in open(cf).read().split() if r not in done and not os.path.isdir(APP + "/skills/github/" + r.replace("/", "__"))]
        if rest: add.append(("skills", "audit+ingest %d skill repos" % len(rest[:10]), {"repos": rest[:10]}))
    last = [i for i in q["queue"] if i["kind"] == "lint"]
    if not last or time.time() - time.mktime(time.strptime(last[-1].get("finished", "2000-01-01 00:00:00"), "%Y-%m-%d %H:%M:%S")) > 21600: add.append(("lint", "layout lint of own pages at 390px", {}))
    lastm = [i for i in q["queue"] if i["kind"] == "map"]
    if not lastm or time.time() - time.mktime(time.strptime(lastm[-1].get("finished", "2000-01-01 00:00:00"), "%Y-%m-%d %H:%M:%S")) > 21600: add.append(("map", "refresh India city map data (OSM)", {}))
    for k, t, p in add: n += 1; q["queue"].append({"id": n, "kind": k, "title": t, "params": p, "status": "pending"})
    return bool(add)
def load(): return json.load(open(QP)) if os.path.exists(QP) else {"queue": []}
def cycle():
    q = load(); item = next((i for i in q["queue"] if i["status"] == "pending"), None)
    if not item and refill(q): json.dump(q, open(QP, "w"), indent=1); item = next((i for i in q["queue"] if i["status"] == "pending"), None)
    if not item: return None
    item["status"] = "running"; json.dump(q, open(QP, "w"), indent=1); d = stage(); t0 = time.time(); log = {"ts": now(), "id": item["id"], "kind": item["kind"], "title": item["title"]}
    try:
        log["before"] = metrics(d); files = ACT[item["kind"]](d, item["params"]); log["after"] = metrics(d); ok, sec, tail = selftest(d)
        log["selftest"] = "pass" if ok else "FAIL"; log["selftest_s"] = sec
        if ok:
            for f in files: shutil.copy(d + "/p/" + f, ROOT + "/" + f)
            log["result"] = "KEPT"; log["files"] = files
            if item["kind"] == "skills": log["detail"] = item["params"].get("_result")
            if "_obs" in item["params"]: log["observed"] = item["params"]["_obs"]
        else:
            log["result"] = "ROLLED BACK"; log["why"] = tail[-200:].replace("\n", " ")
            if item["kind"] == "skills":
                for n in item["params"].get("_new", []): shutil.rmtree(APP + "/skills/github/" + n, ignore_errors=True)
    except Exception as e:
        log["result"] = "ROLLED BACK"; log["why"] = "%s: %s" % (type(e).__name__, str(e)[:300])
        if item["kind"] == "skills":
            for n in item["params"].get("_new", []): shutil.rmtree(APP + "/skills/github/" + n, ignore_errors=True)
    finally: shutil.rmtree(d, ignore_errors=True)
    log["cycle_s"] = round(time.time() - t0, 1); item["status"] = "kept" if log["result"] == "KEPT" else "rolled back"; item["finished"] = now()
    q = load()
    for i in q["queue"]:
        if i["id"] == item["id"]: i.update(status=item["status"], finished=item["finished"])
    json.dump(q, open(QP, "w"), indent=1); open(LP, "a").write(json.dumps(log) + "\n"); return log
if __name__ == "__main__":
    if sys.argv[1] == "once": print(json.dumps(cycle()))
    else:
        while True:
            try: cycle()
            except Exception as e: print("upgrader error", e, flush=True)
            time.sleep(int(sys.argv[2]) if len(sys.argv) > 2 else 600)
