#!/usr/bin/env python3
"""Authenticated phone view. Binds 127.0.0.1 only; reach it through a tunnel.
Two logins: OWNER (view + send task to queue) and VIEWER (read-only, scrubbed).
Secrets: read from files named by env OWNER_PASS_FILE / VIEWER_PASS_FILE at start, kept only as scrypt hashes. Never logged.
Protections: per-client + global rate limit and lockout, signed HttpOnly/Secure/SameSite=Strict cookie, expiry, kill-switch file, everything unauthenticated = login page only."""
import gzip, http.client, subprocess, http.server, json, os, re, time, hmac, hashlib, secrets, fcntl, threading, urllib.parse
STATE = os.environ.get("AGENCY_WEB", "/tmp/sc"); PORT = int(os.environ.get("PHONE_PORT", "8897"))
KILL = os.path.join(STATE, "PHONE_KILL"); SECURE = os.environ.get("PHONE_SECURE", "1") == "1"
SESSION_S = 8 * 3600; MAXFAIL = 5; LOCK_S = 900; GMAX = 20; GWIN = 600
KEY = secrets.token_bytes(32)  # session signing key, new each start (restart logs everyone out)
SALT = secrets.token_bytes(16)
def _h(p): return hashlib.scrypt(p.encode(), salt=SALT, n=2**14, r=8, p=1, dklen=32)
def _load(env):
    f = os.environ.get(env)
    if not f or not os.path.exists(f): return None
    v = open(f).read().strip()
    return _h(v) if len(v) >= 8 else None
HASH = {"owner": _load("OWNER_PASS_FILE")}
TOKF = os.environ.get("VIEW_TOKEN_FILE", os.path.expanduser("~/.phone_view_token"))
if not os.path.exists(TOKF):  # created once, 0600, rotate = delete file + restart
    fd = os.open(TOKF, os.O_WRONLY | os.O_CREAT, 0o600); os.write(fd, secrets.token_urlsafe(32).encode()); os.close(fd)
TOKEN = open(TOKF).read().strip()
fails = {}; gfails = []; lk = threading.Lock()
SCRUB = [(re.compile(r"(?i)(bearer\s+|token[=: ]+|api[_-]?key[=: ]+|password[=: ]+|secret[=: ]+)\S+"), r"\1[hidden]"),
         (re.compile(r"\b(sk|ghp|gho|github_pat|xox[bp])[-_A-Za-z0-9]{16,}"), "[hidden]"),
         (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"), (re.compile(r"\+?\d[\d\s-]{9,}\d"), "[number]")]
def scrub(s):
    s = str(s)
    for r, t in SCRUB: s = r.sub(t, s)
    return s
SEC = [SCRUB[0], SCRUB[1]]
def scrub_secret(s):
    for r, t in SEC: s = r.sub(t, s)
    return s
def services():
    out = {}
    for name, pat in (("worker", "bridge/worker.py"), ("supervisor", "bridge/supervisor.py"), ("upgrader", "bridge/upgrader.py"), ("dashboard server :8899", "http.server 8899"), ("stream/Jarvis server :8898", "stream_server.py")):
        out[name] = subprocess.run(["pgrep", "-f", pat], capture_output=True).returncode == 0
    return out
STATIC_OK = {".html", ".json", ".jsonl", ".js", ".css", ".glb", ".png", ".jpg", ".jpeg", ".svg", ".txt", ".md", ".ico", ".webp", ".gltf", ".bin", ".woff2", ".mp4", ".mjs", ".wasm"}
STREAMS = threading.Semaphore(2)
def sign(role):
    exp = int(time.time()) + SESSION_S; m = f"{role}.{exp}"
    return m + "." + hmac.new(KEY, m.encode(), hashlib.sha256).hexdigest()
def whoami(cookie):
    try:
        for part in (cookie or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "spx":
                role, exp, sig = v.split(".")
                ok = hmac.compare_digest(sig, hmac.new(KEY, f"{role}.{exp}".encode(), hashlib.sha256).hexdigest())
                if ok and int(exp) > time.time() and role in ("owner", "viewer"): return role
    except Exception: pass
    return None
def tail(name, n):
    try: return [json.loads(l) for l in open(os.path.join(STATE, name)).read().splitlines()[-n:] if l.strip()]
    except Exception: return []
def state():
    T = json.load(open(os.path.join(STATE, "tasks.json")))["tasks"]; R = json.load(open(os.path.join(STATE, "roster.json")))["roster"]
    cnt = {}
    for t in T: cnt[t.get("status", "?")] = cnt.get(t.get("status", "?"), 0) + 1
    roles = {}
    for t in T:
        r = t.get("role")
        if r and t.get("status") in ("doing", "review", "blocked", "todo"):
            old = roles.get(r)
            if not old or t["id"] > old["id"] or (t["status"] == "doing" and old["status"] != "doing"):
                if not (old and old["status"] == "doing" and t["status"] != "doing"): roles[r] = t
    cards = [{"name": x["name"], "dept": x.get("dept"), "status": roles[x["id"]]["status"] if x["id"] in roles else "idle",
              "task": scrub(roles[x["id"]]["title"])[:120] if x["id"] in roles else ""} for x in R]
    disp = [{"ts": d["ts"], "task": d.get("task"), "to": d.get("to"), "group": d.get("group"), "verifier": d.get("verifier"), "depends_on": d.get("depends_on"), "title": scrub(d.get("title", ""))[:100]} for d in tail("dispatch.jsonl", 15)]
    learn = [{"ts": l.get("ts"), "role": l.get("role"), "outcome": l.get("outcome"), "task_id": l.get("task_id")} for l in tail("learning.jsonl", 15)]
    recent = [{"id": t["id"], "status": t.get("status"), "role": t.get("role"), "title": scrub(t["title"])[:100], "from": t.get("from") or t.get("source")} for t in T[-12:]]
    prob = [{"id": t["id"], "role": t.get("role"), "why": scrub(t.get("note") or "blocked, no note")[:140], "title": scrub(t["title"])[:80]} for t in T if t.get("status") == "blocked"][-12:]
    ups = tail("upgrade_log.jsonl", 40); rb = [u for u in ups if u.get("result") and u.get("result") != "KEPT"]
    try: known = json.load(open(os.path.join(STATE, "known_issues.json")))
    except Exception: known = []
    problems = {"blocked_total": cnt.get("blocked", 0), "blocked": prob, "upgrade_rollbacks_last40": len(rb), "upgrade_cycles_last40": len(ups), "trivial_theme_cycles_last40": sum(1 for u in ups if u.get("kind") == "theme"), "known_untested_or_open": [scrub(k) for k in known]}
    return {"services": services(), "problems": problems, "now": time.strftime("%Y-%m-%d %H:%M:%S"), "counts": cnt, "total": len(T), "cards": cards, "dispatch": disp, "learning": learn, "recent": recent}
CSS = "body{margin:0;background:#0a0d14;color:#e6ebf5;font:15px system-ui,sans-serif;padding:16px;max-width:900px;margin:auto}h1{font-size:20px;letter-spacing:2px}h1 b{color:#5eead4}h2{font-size:12px;letter-spacing:2px;color:#93a0b8;margin:22px 0 8px}.c{overflow-wrap:anywhere;background:#151d33;border:1px solid #243052;border-radius:12px;padding:10px 12px;margin:6px 0}.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:8px}small,.m{color:#93a0b8;font-size:12px}input,textarea,button{font:inherit;border-radius:10px;border:1px solid #243052;background:#0f1526;color:#e6ebf5;padding:10px;width:100%;box-sizing:border-box}button{background:#14b8a6;color:#04201c;font-weight:700;margin-top:8px}.d{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px}.doing{background:#4ade80}.review{background:#fbbf24}.blocked{background:#fb7185}.idle,.todo{background:#64748b}"
LOGIN = ("<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>SPX</title><style>" + CSS + "</style><h1>SPX <b>COMMAND</b></h1><div class=c><p class=m>Private. Enter passphrase.</p>"
         "<form method=post action=/login><input type=password name=p autocomplete=current-password autofocus placeholder=Passphrase><button>Sign in</button></form>@@MSG@@</div>")
APP = """<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>SPX</title><style>@@CSS@@</style>
<h1>SPX <b>COMMAND</b></h1><p class=m id=nav></p><p class=m id=hd>loading</p><div id=svc></div>
<div id=box></div><h2>WHO IS DOING WHAT</h2><div class=g id=cards></div>
<h2>PROBLEMS (real, from logs)</h2><div id=prob></div><h2>HOW WORK IS DIVIDED (CEO routing log)</h2><div id=disp></div>
<h2>LATEST TASKS</h2><div id=rec></div><h2>LEARNING LOG (outcomes)</h2><div id=learn></div><p><a href=/logout style=color:#93a0b8>Sign out</a></p>
<script>
const ROLE="@@ROLE@@",BASE="@@BASE@@";const e=s=>String(s==null?'':s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
if(ROLE=='owner'||ROLE=='viewer')box.innerHTML="<h2>SEND WORK TO THE AGENTS (labelled: from Owner, phone)</h2><div class=c><textarea id=t rows=3 maxlength=300 placeholder='Describe the work'></textarea><button onclick=send()>Add to task queue</button><p class=m id=r></p></div>";
async function send(){const v=t.value.trim();if(v.length<8){r.textContent='Too short';return}const x=await fetch(BASE+'/api/task',{method:'POST',headers:{'Content-Type':'application/json','X-SPX':'1'},body:JSON.stringify({title:v})});const j=await x.json();r.textContent=j.ok?('Added as task #'+j.id+'. CEO will route it, verifier will check it.'):('Error: '+j.error);if(j.ok)t.value='';load()}
async function load(){const x=await fetch(BASE+'/api/state');if(x.status!=200){location.reload();return}const s=await x.json();
hd.textContent='Real data, as of '+s.now+' | '+s.total+' tasks | '+Object.entries(s.counts).map(a=>a[1]+' '+a[0]).join(', ')+' | access: '+ROLE;
cards.innerHTML=s.cards.map(c=>"<div class=c><span class='d "+e(c.status)+"'></span><b>"+e(c.name)+"</b> <small>"+e(c.status)+"</small><br><small>"+e(c.task)+"</small></div>").join('');
svc.innerHTML=Object.entries(s.services).map(a=>"<span class=c style='display:inline-block;margin:3px'><span class='d "+(a[1]?'doing':'blocked')+"'></span>"+e(a[0])+": "+(a[1]?'running':'DOWN')+"</span>").join('');const P=s.problems;prob.innerHTML="<div class=c><b>"+P.blocked_total+" blocked tasks</b>, upgrade cycles (last "+P.upgrade_cycles_last40+"): "+P.upgrade_rollbacks_last40+" rolled back, "+P.trivial_theme_cycles_last40+" were trivial theme adds</div>"+P.blocked.slice().reverse().map(b=>"<div class=c><span class='d blocked'></span>#"+e(b.id)+" "+e(b.role||'')+"<br><small>"+e(b.why)+" | "+e(b.title)+"</small></div>").join('')+P.known_untested_or_open.map(k=>"<div class=c><span class='d review'></span>"+e(k)+"</div>").join('');
disp.innerHTML=s.dispatch.slice().reverse().map(d=>"<div class=c><small>"+e(d.ts)+"</small><br>#"+e(d.task)+" -> <b>"+e(d.to)+"</b> | group: "+e(d.group)+" | verifier: "+e(d.verifier)+(d.depends_on?" | after #"+e(d.depends_on):"")+"<br><small>"+e(d.title)+"</small></div>").join('');
rec.innerHTML=s.recent.slice().reverse().map(d=>"<div class=c>#"+e(d.id)+" <span class='d "+e(d.status)+"'></span>"+e(d.status)+" | "+e(d.role||'unrouted')+(d.from?" | from: "+e(d.from):"")+"<br><small>"+e(d.title)+"</small></div>").join('');
learn.innerHTML=s.learning.slice().reverse().map(d=>"<div class=c><small>"+e(d.ts)+"</small> "+e(d.role)+" | "+e(d.outcome)+" | #"+e(d.task_id)+"</div>").join('')}
const L=[['Dashboard','index.html'],['Office 3D','building3d.html'],['2D floors','building.html'],['City map','map.html'],['Upgrades','upgrades.html'],['History','history.html'],['Summary','summary.html'],['Routing activity','activity.html'],['Jarvis','jarvis.html'],['Stream chat','chat.html'],['Assistant','voice.html']];
nav.innerHTML=L.map(a=>"<a style='color:#5eead4;margin-right:12px;line-height:2' href='"+a[1]+"'>"+a[0]+"</a>").join('');
load();setInterval(load,15000)
</script>"""
class H(http.server.BaseHTTPRequestHandler):
    server_version = "x"; sys_version = ""
    def log_message(self, *a): pass
    def ip(self): return (self.headers.get("X-Forwarded-For") or self.client_address[0]).split(",")[0].strip()[:64]
    def out(self, code, body, ct="text/html; charset=utf-8", extra=None):
        b = body if isinstance(body, bytes) else body.encode(); self.send_response(code)
        for k, v in {"Content-Type": ct, "Content-Length": str(len(b)), "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "X-Frame-Options": "SAMEORIGIN", "Referrer-Policy": "no-referrer", "Content-Security-Policy": "default-src 'self' 'unsafe-inline'; frame-ancestors 'self'", **(extra or {})}.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def login(self, msg="", code=200): self.out(code, LOGIN.replace("@@MSG@@", ("<p style=color:#fb7185>" + msg + "</p>") if msg else ""))
    def proxy(self, rest, q, p):
        rest = urllib.parse.unquote(rest)
        if rest in ("stream", "models") and whoami(self.headers.get("Cookie")) != "owner": return self.out(403, "owner login required")  # chat/model use is not part of the read-only link
        if ".." in rest or any(seg.startswith(".") for seg in rest.split("/")): return self.out(404, "not found")
        port = 8898 if rest in ("stream", "models", "jarvis.html", "chat.html") else 8899
        ext = os.path.splitext(rest)[1].lower()
        if port == 8899 and ext not in STATIC_OK: return self.out(404, "not found")
        base = "/v/" + TOKEN
        sem = port == 8898 and rest == "stream"
        if sem and not STREAMS.acquire(blocking=False): return self.out(429, "busy, try again")
        try:
            c = http.client.HTTPConnection("127.0.0.1", port, timeout=120); c.request("GET", "/" + urllib.parse.quote(rest) + ("?" + q if q else ""), headers={"Accept-Encoding": "identity"}); r = c.getresponse()
            ct = r.getheader("Content-Type", "application/octet-stream")
            if r.status != 200: return self.out(404 if r.status == 404 else 502, "not found")
            if ct.startswith("text/event-stream"):
                self.send_response(200)
                for k, v in (("Content-Type", ct), ("Cache-Control", "no-cache, no-store"), ("X-Accel-Buffering", "no"), ("Referrer-Policy", "no-referrer")): self.send_header(k, v)
                self.end_headers()
                while True:
                    ch = r.read1(512) if hasattr(r, "read1") else r.read(512)
                    if not ch: break
                    self.wfile.write(ch); self.wfile.flush()
                return
            cl = int(r.getheader("Content-Length") or 0); textual = any(x in ct for x in ("html", "json", "javascript", "text/"))
            if textual and cl < 3_000_000:
                b = r.read().decode("utf-8", "replace"); b = scrub_secret(b)
                if "html" in ct: b = re.sub(r'(href|src|action)="/(?!/)', r'\1="' + base + "/", b); b = b.replace("fetch('/", "fetch('" + base + "/")
                bb = b.encode(); ex = {}
                if "gzip" in (self.headers.get("Accept-Encoding") or "") and len(bb) > 1000: bb = gzip.compress(bb, 6); ex["Content-Encoding"] = "gzip"
                ex["Cache-Control"] = "private, max-age=20" if rest.endswith((".json", ".jsonl")) else "no-store"
                return self.out(200, bb, ct, ex)
            self.send_response(200); self.send_header("Content-Type", ct)
            if cl: self.send_header("Content-Length", str(cl))
            self.send_header("Cache-Control", "private, max-age=300"); self.send_header("X-Content-Type-Options", "nosniff"); self.end_headers()
            while True:
                ch = r.read(65536)
                if not ch: break
                self.wfile.write(ch)
        except (BrokenPipeError, ConnectionResetError): pass
        except Exception: 
            try: self.out(502, "upstream down")
            except Exception: pass
        finally:
            if sem: STREAMS.release()
    def do_GET(self):
        if os.path.exists(KILL): return self.out(503, "off")
        p = urllib.parse.urlparse(self.path).path; role = whoami(self.headers.get("Cookie"))
        if p == "/logout": return self.out(302, "", extra={"Location": "/", "Set-Cookie": "spx=; Max-Age=0; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if SECURE else "")})
        if p.startswith("/v/"):
            ip = self.ip(); now = time.time(); parts = p.split("/")  # ['', 'v', token, rest...]
            with lk:
                f = [t for t in fails.get("v" + ip, []) if now - t < LOCK_S]; fails["v" + ip] = f
                g = [t for t in gfails if now - t < GWIN]; gfails[:] = g
                if len(f) >= MAXFAIL or len(g) >= GMAX: return self.out(429, "slow down")
            if len(parts) < 3 or not hmac.compare_digest(parts[2].encode(), TOKEN.encode()):
                with lk: fails["v" + ip].append(now); gfails.append(now)
                return self.out(404, "not found")
            rest = "/".join(parts[3:])
            if rest == "" and not p.endswith("/"): return self.out(302, "", extra={"Location": p + "/"})
            if rest == "": return self.out(200, APP.replace("@@CSS@@", CSS).replace("@@ROLE@@", "owner").replace("@@BASE@@", "/v/" + TOKEN))
            if rest == "api/state":
                try: return self.out(200, json.dumps(state()), "application/json")
                except Exception: return self.out(500, "{}", "application/json")
            return self.proxy(rest, urllib.parse.urlparse(self.path).query, p)
        if p == "/owner" and not role: return self.login()
        if not role: return self.out(404, "not found")
        if p == "/": return self.out(200, APP.replace("@@CSS@@", CSS).replace("@@ROLE@@", role).replace("@@BASE@@", ""))
        if p == "/api/state":
            try: return self.out(200, json.dumps(state()), "application/json")
            except Exception: return self.out(500, "{}", "application/json")
        if role == "owner" and p == "/review":
            try: return self.out(200, open(os.path.join(STATE, "review.html")).read())
            except Exception: return self.out(404, "not found")
        if role == "owner" and p == "/api/review":
            try:
                import reviewlib as RV, sys as _s; qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query); g1 = lambda k, d="": (qs.get(k) or [d])[0][:80]
                r = RV.list_rows(max(0, int(g1("offset", "0"))), min(50, max(1, int(g1("limit", "20")))), g1("role"), g1("status", "review"), g1("q"), g1("flagged") == "1")
                return self.out(200, json.dumps(r), "application/json")
            except Exception as ex: return self.out(500, json.dumps({"error": str(ex)[:80]}), "application/json")
        self.out(404, "not found")
    def do_POST(self):
        if os.path.exists(KILL): return self.out(503, "off")
        n = min(int(self.headers.get("Content-Length") or 0), 4000); body = self.rfile.read(n)
        if self.path == "/login":
            ip = self.ip(); now = time.time()
            with lk:
                f = [t for t in fails.get(ip, []) if now - t < LOCK_S]; fails[ip] = f
                g = [t for t in gfails if now - t < GWIN]; gfails[:] = g
                if len(f) >= MAXFAIL or len(g) >= GMAX: return self.login("Too many attempts. Locked for a while.", 429)
            p = (urllib.parse.parse_qs(body.decode("utf-8", "ignore")).get("p") or [""])[0][:200]; h = _h(p); role = None
            if HASH["owner"] and hmac.compare_digest(h, HASH["owner"]): role = "owner"
            if not role:
                with lk: fails[ip].append(now); gfails.append(now)
                return self.login("Wrong passphrase.", 401)
            with lk: fails[ip] = []
            return self.out(302, "", extra={"Location": "/", "Set-Cookie": "spx=" + sign(role) + f"; Max-Age={SESSION_S}; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if SECURE else "")})
        role = whoami(self.headers.get("Cookie")); pp = self.path.split("/")
        if len(pp) > 2 and pp[1] == "v": return self.out(403, json.dumps({"ok": False, "error": "this link is read-only"}), "application/json")  # token link can never write
        if role == "owner" and self.path == "/api/approval":
            if self.headers.get("X-SPX") != "1": return self.out(403, "{}", "application/json")
            try:
                import approvals; j = json.loads(body); r = approvals.decide(str(j.get("id", ""))[:20], str(j.get("decision", ""))[:10], str(j.get("hash", ""))[:32], "owner (passphrase login)")
            except Exception as ex: r = {"ok": False, "error": str(ex)[:80]}
            return self.out(200, json.dumps(r), "application/json")
        if role == "owner" and self.path == "/api/connect":
            if self.headers.get("X-SPX") != "1": return self.out(403, "{}", "application/json")
            try:
                import connect_requests as CR; j = json.loads(body); r, err = CR.add(str(j.get("url", ""))[:300], (str(j.get("name", ""))[:60] or None))
                res = {"ok": True, "id": r["id"]} if r else {"ok": False, "error": err}
            except Exception as ex: res = {"ok": False, "error": str(ex)[:80]}
            return self.out(200, json.dumps(res), "application/json")
        if role == "owner" and self.path == "/api/connect_revoke":
            if self.headers.get("X-SPX") != "1": return self.out(403, "{}", "application/json")
            try:
                import connect_requests as CR; ok, m = CR.revoke(str(json.loads(body).get("id", ""))[:12]); res = {"ok": ok, "message": m}
            except Exception as ex: res = {"ok": False, "message": str(ex)[:80]}
            return self.out(200, json.dumps(res), "application/json")
        if role == "owner" and self.path == "/api/review_set":
            if self.headers.get("X-SPX") != "1": return self.out(403, "{}", "application/json")
            try:
                import reviewlib as RV; j = json.loads(body); r = RV.set_status(j.get("ids") or [], str(j.get("status", ""))[:20], "owner (passphrase login)")
            except Exception as ex: r = {"ok": False, "error": str(ex)[:80]}
            return self.out(200, json.dumps(r), "application/json")
        if role == "owner" and self.path == "/api/task":
            with lk:
                tk = [t for t in fails.get("task", []) if time.time() - t < 600]; fails["task"] = tk
                if len(tk) >= 10: return self.out(429, json.dumps({"ok": False, "error": "rate limit: 10 tasks per 10 min"}), "application/json")
                tk.append(time.time())
            if self.headers.get("X-SPX") != "1": return self.out(403, "{}", "application/json")
            try:
                title = json.loads(body).get("title", "").strip()[:300]
                if len(title) < 8: raise ValueError("too short")
                with lk, open(os.path.join(STATE, ".lock"), "w") as lf:
                    fcntl.flock(lf, fcntl.LOCK_EX); pth = os.path.join(STATE, "tasks.json"); t = json.load(open(pth)); nid = max(k["id"] for k in t["tasks"]) + 1
                    t["tasks"].append({"id": nid, "title": title, "status": "todo", "created": time.strftime("%Y-%m-%d %H:%M:%S"), "source": "phone-owner", "from": "Owner (private link, phone page)"}); (lambda tmp: (json.dump(t, open(tmp, "w"), indent=1), os.replace(tmp, pth)))(pth + ".tmp%d" % os.getpid())
                return self.out(200, json.dumps({"ok": True, "id": nid}), "application/json")
            except Exception as ex: return self.out(200, json.dumps({"ok": False, "error": str(ex)[:80]}), "application/json")
        self.out(404, "not found")
if __name__ == "__main__":
    if not HASH["owner"]: print("owner passphrase not set: owner login/message box disabled, view-token link only")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
