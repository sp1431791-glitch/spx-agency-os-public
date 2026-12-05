#!/usr/bin/env python3
"""Agency control API. 127.0.0.1 only. Auth fails closed. Every call is audit-logged.
Actions: bootcamp_pause/resume, worker_pause/resume, kill_on/off. Nothing else.
Password: env AGENCY_PASS, else file ~/.agency_ctl_pass (created 0600 on first start, never printed)."""
import http.server, json, os, time, hmac, secrets, threading
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc"); PORT = int(os.environ.get("CTL_PORT", "8896"))
CD = os.path.join(WEB, "control"); os.makedirs(CD, exist_ok=True)
AUD = os.path.expanduser("~/agency_deploy/audit"); os.makedirs(AUD, exist_ok=True); AUDF = os.path.join(AUD, "control_audit.jsonl")
PF = os.path.expanduser("~/.agency_ctl_pass")
ORIGINS = {"http://localhost:8899", "http://127.0.0.1:8899"}
def passwd():
    p = os.environ.get("AGENCY_PASS")
    if p: return p
    if not os.path.exists(PF):
        fd = os.open(PF, os.O_WRONLY | os.O_CREAT, 0o600); os.write(fd, secrets.token_urlsafe(18).encode()); os.close(fd)
    return open(PF).read().strip()
PW = passwd()
FLAGS = {"bootcamp": os.path.join(CD, "PAUSE_BOOTCAMP"), "worker": os.path.join(CD, "PAUSE_WORKER"), "kill": os.path.join(WEB, "PHONE_KILL")}
ACT = {"bootcamp_pause": ("bootcamp", 1), "bootcamp_resume": ("bootcamp", 0), "worker_pause": ("worker", 1), "worker_resume": ("worker", 0), "kill_on": ("kill", 1), "kill_off": ("kill", 0)}
fails = {}; lk = threading.Lock()
def state(): return {k: os.path.exists(v) for k, v in FLAGS.items()}
def audit(action, result, who):
    with open(AUDF, "a") as f: f.write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "action": action, "result": result, "client": who}) + "\n")
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code)
        o = self.headers.get("Origin")
        if o in ORIGINS: self.send_header("Access-Control-Allow-Origin", o); self.send_header("Vary", "Origin")
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204); o = self.headers.get("Origin")
        if o in ORIGINS:
            self.send_header("Access-Control-Allow-Origin", o); self.send_header("Access-Control-Allow-Headers", "X-Ctl-Pass, Content-Type"); self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.end_headers()
    def auth(self):
        c = self.client_address[0]
        with lk:
            n, t = fails.get(c, (0, 0))
            if n >= 5 and time.time() - t < 900: self._send(429, {"ok": False, "error": "locked"}); return False
        got = self.headers.get("X-Ctl-Pass", "")
        if got and hmac.compare_digest(got.encode(), PW.encode()): return True
        with lk: fails[c] = (fails.get(c, (0, 0))[0] + 1, time.time())
        audit("auth", "denied", c); self._send(401, {"ok": False, "error": "auth"}); return False
    def do_GET(self):
        if self.path != "/ctl/state": return self._send(404, {"ok": False})
        if self.auth(): self._send(200, {"ok": True, "state": state()})
    def do_POST(self):
        if self.path != "/ctl/do": return self._send(404, {"ok": False})
        if not self.auth(): return
        try: a = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 1000)) or b"{}").get("action")
        except Exception: a = None
        if a not in ACT: audit(str(a)[:30], "rejected", self.client_address[0]); return self._send(400, {"ok": False, "error": "unknown action"})
        k, on = ACT[a]; p = FLAGS[k]
        try:
            if on: open(p, "w").write(time.strftime("%Y-%m-%d %H:%M:%S"))
            elif os.path.exists(p): os.remove(p)
            ok = os.path.exists(p) == bool(on)
        except Exception as e: ok = False
        audit(a, "ok" if ok else "failed", self.client_address[0]); self._send(200, {"ok": ok, "state": state()})
if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
