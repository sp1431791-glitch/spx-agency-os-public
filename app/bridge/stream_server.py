#!/usr/bin/env python3
"""Local-only (127.0.0.1) streaming chat. GET /chat.html = page, GET /stream?q=..&task=chat|code = server-sent events, tokens as the local model produces them.
Uses models/router.py (fastest benchmarked model per task). No auth because it is loopback only; do not expose it."""
import http.server, json, os, sys, urllib.parse, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models")); import router
WEBD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web"); PAGE = os.path.join(WEBD, "chat.html"); STATE = os.environ.get("AGENCY_WEB", WEBD); FILES = {"/jarvis.html": WEBD, "/tasks.json": STATE, "/roster.json": STATE}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path in ("/", "/chat.html"):
            b = open(PAGE, "rb").read(); self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
        if u.path in FILES:
            b = open(os.path.join(FILES[u.path], u.path[1:]), "rb").read(); self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8" if u.path.endswith("html") else "application/json"); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b); return
        if u.path == "/models":
            b = json.dumps(router.table()).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b); return
        if u.path != "/stream": self.send_error(404); return
        q = urllib.parse.parse_qs(u.query); prompt = (q.get("q") or [""])[0][:2000]; task = (q.get("task") or ["chat"])[0]
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Cache-Control", "no-cache"); self.end_headers()
        t0 = time.time(); n = 0
        try:
            for mid, tok in router.stream(prompt, task if task in ("chat", "code", "summary") else "chat", 300):
                n += 1; self.wfile.write(("data: " + json.dumps({"model": mid, "t": tok}) + "\n\n").encode()); self.wfile.flush()
            self.wfile.write(("data: " + json.dumps({"done": True, "tokens": n, "seconds": round(time.time() - t0, 1)}) + "\n\n").encode())
        except Exception as e:
            self.wfile.write(("data: " + json.dumps({"error": str(e)[:200]}) + "\n\n").encode())
    def do_POST(self):  # internal only: adds ONE backlog card for the CEO to route. Never sends, calls or pays.
        if self.path != "/task": self.send_error(404); return
        try:
            n = int(self.headers.get("Content-Length", 0)); title = json.loads(self.rfile.read(min(n, 4000))).get("title", "").strip()[:300]
            if len(title) < 8: raise ValueError("task text too short")
            import fcntl
            with open(os.path.join(STATE, ".lock"), "w") as lk:
                fcntl.flock(lk, fcntl.LOCK_EX); p = os.path.join(STATE, "tasks.json"); t = json.load(open(p)); nid = max(k["id"] for k in t["tasks"]) + 1
                t["tasks"].append({"id": nid, "title": title, "status": "todo", "created": time.strftime("%Y-%m-%d %H:%M:%S"), "source": "jarvis-text-confirmed"}); json.dump(t, open(p, "w"), indent=1)
            out = {"ok": True, "id": nid}
        except Exception as e: out = {"ok": False, "error": str(e)[:120]}
        b = json.dumps(out).encode(); self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers(); self.wfile.write(b)
if __name__ == "__main__": http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("STREAM_PORT", "8898"))), H).serve_forever()
