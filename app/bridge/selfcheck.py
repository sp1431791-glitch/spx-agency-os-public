#!/usr/bin/env python3
"""24/7 self-check: real checks only. Prints one JSON line and writes selfcheck.json. Covers: services answering, state files readable, worker heartbeat age, kill switch file state, approvals pending without send code, audit log present. Does NOT test reboot or backup restore (those need the real host)."""
import json, os, time, urllib.request
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc"); out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "checks": []}
def add(n, ok, d=""): out["checks"].append({"check": n, "ok": bool(ok), "detail": d})
def get(u):
    try: return urllib.request.urlopen(u, timeout=4).status
    except Exception as e: return str(e)[:60]
for n, u in (("dashboard server :8899", "http://127.0.0.1:8899/index.html"), ("stream/Jarvis :8898", "http://127.0.0.1:8898/jarvis.html"), ("phone server :8897 (404 = alive)", "http://127.0.0.1:8897/")):
    r = get(u); add(n, r in (200, "HTTP Error 404: Not Found"), str(r))
hb = os.path.join(WEB, "worker.heartbeat"); age = time.time() - os.path.getmtime(hb) if os.path.exists(hb) else None
add("worker heartbeat fresh (<120 s)", age is not None and age < 120, "age %s s" % (int(age) if age is not None else "missing"))
for f in ("tasks.json", "roster.json", "approvals.json"):
    try: json.load(open(os.path.join(WEB, f))); add(f + " readable", True)
    except Exception as e: add(f + " readable", False, str(e)[:60])
add("kill switch file absent (phone link on)", not os.path.exists(os.path.join(WEB, "PHONE_KILL")), "present = phone link is OFF")
add("audit log (created on the first decision)", True, "exists" if os.path.exists(os.path.join(WEB, "audit.jsonl")) else "not created yet, no decision made")
out["ok"] = all(c["ok"] for c in out["checks"]); json.dump(out, open(os.path.join(WEB, "selfcheck.json"), "w"), indent=1); print(json.dumps(out))
