#!/usr/bin/env python3
"""Offline self-test: no real tokens, no internet. Exit 1 on any failure."""
import json, os, shutil, subprocess, sys, tempfile, threading, time, http.server, socketserver
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP = ROOT + "/app"
ok = True
def check(name, cond, extra=""):
    global ok; print(("PASS " if cond else "FAIL ") + name + (" " + str(extra) if extra and not cond else "")); ok &= bool(cond)
tmp = tempfile.mkdtemp(); web = tmp + "/web"; data = tmp + "/data"; os.makedirs(data)
shutil.copytree(APP + "/web", web, ignore=shutil.ignore_patterns("node_modules", "spx3d"))
for f in ["building.html", "building3d.html", "roster.json", "tasks.json"]: check("web file " + f, os.path.exists(APP + "/web/" + f))
for f in ["spx3d/CesiumMan.glb", "spx3d/furn/desk.glb", "spx3d/chars/character-male-a.glb", "node_modules/three/build/three.module.js"]: check("asset " + f, os.path.exists(APP + "/web/" + f))
check("faces", len([f for f in os.listdir(APP + "/web/faces") if f.endswith(".svg")]) >= 21)
check("skills index", os.path.exists(APP + "/skills/skills/INDEX.md") or os.path.exists(APP + "/skills/INDEX.md"))
check("cinematic skill", os.path.exists(APP + "/skills/skills/media/cinematic-film/LICENSE") or os.path.exists(APP + "/skills/media/cinematic-film/LICENSE"))
check(".env.template has no secrets", all(l.split("=", 1)[1].strip() in ("", "owner", "127.0.0.1", "8080", "0") for l in open(ROOT + "/.env.template") if "=" in l and not l.startswith("#")))
# providers
env = dict(os.environ, AGENCY_WEB=web, AGENCY_DATA=data, AGENCY_APP=APP, PROVIDERS_FILE=APP + "/providers.json")
r = subprocess.run([sys.executable, APP + "/providers.py"], capture_output=True, text=True, env=env); check("providers.py runs", r.returncode == 0, r.stderr[-200:]); print("   ", r.stdout.strip())
# funnel on empty crm
import sqlite3; c = sqlite3.connect(data + "/crm.db"); c.executescript("CREATE TABLE leads(id INTEGER PRIMARY KEY,src_id TEXT,name TEXT,need TEXT,country TEXT,lang TEXT,source TEXT,source_url TEXT,found_on TEXT,stage TEXT DEFAULT 'found',channel_ok TEXT,consent TEXT)"); c.commit()
r = subprocess.run([sys.executable, APP + "/leads/funnel.py"], capture_output=True, text=True, env=env); check("funnel.py", r.returncode == 0 and json.load(open(web + "/funnel.json"))["leads_found"] == 0, r.stderr[-200:])
# fake telegram
sent = []; queue = [{"update_id": 1, "message": {"chat": {"id": 111}, "text": "/task build-lead make a test page"}},
 {"update_id": 2, "message": {"chat": {"id": 999}, "text": "/task build-lead intruder"}},
 {"update_id": 3, "message": {"chat": {"id": 111}, "text": "/status"}},
 {"update_id": 4, "message": {"chat": {"id": 111}, "text": "plain idea card"}},
 {"update_id": 5, "message": {"chat": {"id": 111}, "text": "/done 1 test lesson"}},
 {"update_id": 6, "message": {"chat": {"id": 111}, "text": "haan ab12"}}]
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); body = json.loads(self.rfile.read(n) or b"{}")
        if self.path.endswith("/getUpdates"): res = {"ok": True, "result": [q for q in queue if q["update_id"] >= body.get("offset", 0)]}
        else: sent.append(body); res = {"ok": True, "result": {}}
        b = json.dumps(res).encode(); self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
srv = socketserver.TCPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
benv = dict(env, TELEGRAM_API_BASE="http://127.0.0.1:%d" % srv.server_address[1], TELEGRAM_BOT_TOKEN="TEST", TELEGRAM_ALLOWED_CHAT_IDS="111", BRIDGE_ONCE="1")
r = subprocess.run([sys.executable, APP + "/bridge/bridge.py"], capture_output=True, text=True, env=benv, timeout=60); check("bridge ran", r.returncode == 0, r.stderr[-300:])
t = json.load(open(web + "/tasks.json"))["tasks"]
check("task created from allowed chat", any(x["title"] == "make a test page" for x in t))
check("intruder chat ignored", not any("intruder" in x["title"] for x in t))
check("replies sent only to allowed chat", sent and all(str(s["chat_id"]) == "111" for s in sent))
check("backlog card from plain text", any(x["title"] == "plain idea card" and x["status"] == "todo" for x in t))
check("done + learning log", any(x["id"] == 1 and x["status"] == "done" for x in t) and "test lesson" in open(web + "/learning.jsonl").read())
check("approval verdict recorded", json.load(open(web + "/approvals.json"))["verdicts"][0]["code"] == "AB12")
check("heartbeat written", os.path.exists(web + "/bridge.heartbeat"))
r = subprocess.run([sys.executable, APP + "/bridge/emit_server.py"], capture_output=True, text=True, env=dict(env, EMIT_ONCE="1")); st = json.load(open(web + "/status.json")); check("emit_server status.json", r.returncode == 0 and len(st["agents"]) == 2, r.stderr[-200:])
# worker against a fake OpenAI-compatible server
class O(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        b = json.dumps({"choices": [{"message": {"content": "Plan: x\n```html\n<html><body>hi</body></html>\n```"}}]}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
osrv = socketserver.TCPServer(("127.0.0.1", 0), O); threading.Thread(target=osrv.serve_forever, daemon=True).start()
pf = tmp + "/prov.json"; json.dump({"providers": [{"id": "fake", "type": "openai-compatible", "base_url": "http://127.0.0.1:%d" % osrv.server_address[1], "key_ref": None, "models": ["m"], "enabled": True}], "routing": {"default": ["fake"], "coding": ["fake"]}}, open(pf, "w"))
tk = json.load(open(web + "/tasks.json")); tk["tasks"].append({"id": 50, "role": "web-coder", "title": "selftest page", "status": "doing"}); json.dump(tk, open(web + "/tasks.json", "w"))
r = subprocess.run([sys.executable, APP + "/bridge/worker.py"], capture_output=True, text=True, env=dict(env, PROVIDERS_FILE=pf, WORKER_ONCE="1"), timeout=60)
t2 = [x for x in json.load(open(web + "/tasks.json"))["tasks"] if x["id"] == 50][0]
check("worker moves task to review (not done)", t2["status"] == "review" and os.path.exists(web + "/outputs/task-50.md") and os.path.exists(web + "/outputs/task-50.html"), r.stderr[-200:] + str(t2))
shutil.rmtree(tmp); print("ALL PASS" if ok else "FAILURES"); sys.exit(0 if ok else 1)
