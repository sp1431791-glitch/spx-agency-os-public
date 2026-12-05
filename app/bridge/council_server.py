#!/usr/bin/env python3
"""Council API. 127.0.0.1 only, password header, fails closed, audit-logged. Free providers only."""
import http.server, json, os, sys, time, hmac, re, threading, secrets
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "council")); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import engine
PORT = int(os.environ.get("COUNCIL_PORT", "8895"))
PF = os.path.expanduser("~/.agency_ctl_pass")
PW = os.environ.get("AGENCY_PASS") or (open(PF).read().strip() if os.path.exists(PF) else None)
ORIGINS = {"http://localhost:8899", "http://127.0.0.1:8899"}
AUDF = os.path.expanduser("~/agency_deploy/audit/council_audit.jsonl"); os.makedirs(os.path.dirname(AUDF), exist_ok=True)
fails = {}; lk = threading.Lock()
def audit(a, r, c):
    with open(AUDF, "a") as f: f.write(json.dumps({"ts": engine.now(), "action": a, "result": r, "client": c}) + "\n")
def addseat(d):
    name = re.sub(r"\s+", " ", str(d.get("name", "")))[:60].strip(); notes = str(d.get("notes", ""))[:30000]
    if not name or len(notes) < 400: return {"ok": False, "error": "need a name and at least 400 characters of pasted public notes"}
    key = re.sub(r"[^a-z]", "", name.lower().split()[-1])[:12] or "x" + secrets.token_hex(2)
    if key in engine.seats(): key += secrets.token_hex(1)
    pillar = str(d.get("pillar", "General"))[:60]; q = str(d.get("question", "What does this person's public work say about it?"))[:160]
    bd = os.path.join(engine.HERE, "brains_full", key); os.makedirs(bd, exist_ok=True)
    open(os.path.join(bd, "sources.md"), "w").write("# Sources (pasted by the owner)\n\n" + notes)
    p = ("From ONLY the notes below, write a brain for an AI advisor persona of " + name + " (not the real person). Output markdown with sections: '# HOT' (core beliefs, 8 bullets), '# PRINCIPLES' (numbered rules), '# FRAMEWORKS', '# POSITIONS' (stances on pricing, hiring, risk, marketing if present), '# VOICE' (how they talk). Quote only short lines that appear verbatim in the notes, tagged (S1). Do not invent facts.\n\nNOTES:\n" + notes)
    t = engine.llm(p)
    for sec, fn in (("HOT", "_hot.md"), ("VOICE", "voice.md")):
        m = re.search(r"# %s\b(.*?)(?=\n# |\Z)" % sec, t, re.S); open(os.path.join(bd, fn), "w").write("# " + sec + "\n" + (m.group(1) if m else t[:3000]))
    for sec, fn in (("PRINCIPLES", "principles.md"), ("FRAMEWORKS", "frameworks.md"), ("POSITIONS", "positions.md")):
        m = re.search(r"# %s\b(.*?)(?=\n# |\Z)" % sec, t, re.S); open(os.path.join(bd, fn), "w").write("# " + sec + "\n" + (m.group(1) if m else ""))
    seat = {"key": key, "name": name, "short": name.split()[-1], "initials": "".join(w[0] for w in name.split())[:2].upper(), "slug": key, "pillar": pillar, "question": q, "dimension": pillar, "color": "#9aa7b8", "custom": True}
    cs = json.load(open(engine.CUSTOM)) if os.path.exists(engine.CUSTOM) else []; cs.append(seat); json.dump(cs, open(engine.CUSTOM, "w"), indent=1)
    return {"ok": True, "seat": seat}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _s(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code); o = self.headers.get("Origin")
        if o in ORIGINS: self.send_header("Access-Control-Allow-Origin", o); self.send_header("Vary", "Origin")
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_OPTIONS(self):
        self.send_response(204); o = self.headers.get("Origin")
        if o in ORIGINS: self.send_header("Access-Control-Allow-Origin", o); self.send_header("Access-Control-Allow-Headers", "X-Ctl-Pass, Content-Type"); self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.end_headers()
    def auth(self):
        c = self.client_address[0]
        with lk:
            n, t = fails.get(c, (0, 0))
            if n >= 5 and time.time() - t < 900: self._s(429, {"ok": False, "error": "locked"}); return False
        g = self.headers.get("X-Ctl-Pass", "")
        if PW and g and hmac.compare_digest(g.encode(), PW.encode()): return True
        with lk: fails[c] = (fails.get(c, (0, 0))[0] + 1, time.time())
        audit("auth", "denied", c); self._s(401, {"ok": False, "error": "auth"}); return False
    def body(self):
        try: return json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 40000)) or b"{}")
        except Exception: return {}
    def do_GET(self):
        if not self.auth(): return
        u = self.path.split("?"); p = u[0]
        if p == "/council/seats": return self._s(200, {"ok": True, "seats": list(engine.seats().values()), "default": json.load(open(os.path.join(engine.HERE, "roster.json")))["default"]})
        if p == "/council/list":
            out = []
            for s in sorted(os.listdir(engine.SESS), reverse=True)[:30]:
                st = json.loads(engine.Session(s).r("status.json", "{}")); c = json.loads(engine.Session(s).r("council.json", "{}")); out.append({"id": s, "decision": c.get("decision"), **{k: st.get(k) for k in ("state", "round", "updated")}})
            return self._s(200, {"ok": True, "sessions": out})
        if p == "/council/session":
            sid = re.sub(r"[^a-zA-Z0-9-]", "", u[1].split("=")[-1] if len(u) > 1 else ""); S = engine.Session(sid)
            if not os.path.isdir(S.dir): return self._s(404, {"ok": False})
            f = lambda n: S.r(n)
            return self._s(200, {"ok": True, "status": json.loads(S.r("status.json", "{}")), "council": json.loads(S.r("council.json", "{}")), "rounds": {i: f(f"round-{i}.md") for i in (1, 2, 3)}, "cruxes": f("cruxes.md"), "draft": f("draft-resolution.md"), "verdict": json.loads(S.r("verdict.json", "null")), "verdict_md": f("verdict.md")})
        self._s(404, {"ok": False})
    def do_POST(self):
        if not self.auth(): return
        d = self.body(); c = self.client_address[0]
        try:
            if self.path == "/council/recommend":
                opts = [str(x)[:200] for x in d.get("options", [])][:5]; dec = str(d.get("decision", ""))[:600]
                if len(dec) < 10: return self._s(400, {"ok": False, "error": "decision too short"})
                audit("recommend", "ok", c); return self._s(200, {"ok": True, "board": engine.recommend(dec, opts)})
            if self.path == "/council/start":
                opts = [str(x)[:200] for x in d.get("options", [])][:5]; dec = str(d.get("decision", ""))[:600]; ss = engine.seats()
                board = {k: {"weight": max(1, min(3, int(v.get("weight", 2)))), "why": str(v.get("why", ""))[:160]} for k, v in d.get("board", {}).items() if k in ss}
                if len(dec) < 10 or len(opts) < 2 or not (2 <= len(board) <= 9): return self._s(400, {"ok": False, "error": "need decision, 2+ options, 2-9 seats"})
                sid = engine.start(dec, opts, str(d.get("business", ""))[:1500], board, "quick" if d.get("mode") == "quick" else "full"); audit("start " + sid, "ok", c); return self._s(200, {"ok": True, "id": sid})
            if self.path == "/council/arena":
                q = str(d.get("question", ""))[:600]
                if d.get("arena") is not True: return self._s(400, {"ok": False, "error": "arena mode is manual: send arena:true. Costs 2N+1 provider calls (Gemini quota)."})
                if len(q) < 10: return self._s(400, {"ok": False, "error": "question too short"})
                sid = engine.start_arena(q, str(d.get("business", ""))[:1500], int(d.get("n", 4))); audit("arena " + sid, "ok", c); return self._s(200, {"ok": True, "id": sid})
            if self.path == "/council/arena_get":
                sid = re.sub(r"[^a-zA-Z0-9-]", "", str(d.get("id", ""))); S = engine.Session(sid)
                return self._s(200, {"ok": True, "status": json.loads(S.r("status.json", "{}")), "answers": S.r("arena-answers.md"), "critiques": S.r("arena-critiques.md"), "verdict": S.r("arena-verdict.md")})
            if self.path == "/council/addseat":
                r = addseat(d); audit("addseat", "ok" if r.get("ok") else "rejected", c); return self._s(200 if r.get("ok") else 400, r)
        except Exception as e: audit(self.path, "failed", c); return self._s(500, {"ok": False, "error": str(e)[:200]})
        self._s(404, {"ok": False})
if __name__ == "__main__":
    if not PW: sys.exit("no control password")
    http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
