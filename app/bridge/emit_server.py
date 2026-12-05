#!/usr/bin/env python3
"""Writes status.json from this package's own real state (no fake agents)."""
import json, os, time, sys
sys.path.insert(0, os.environ.get("AGENCY_APP", "/app"))
WEB = os.environ.get("AGENCY_WEB", "/srv/web")
def jl(n, d):
    try: return json.load(open(os.path.join(WEB, n)))
    except Exception: return d
def once():
    t = jl("tasks.json", {"tasks": []}); k = {"todo": [], "doing": [], "done": []}
    for x in t["tasks"]:
        s = x["status"]; k["doing" if s == "review" else (s if s in k else "todo")].append(("[review] " if s == "review" else "[blocked] " if s == "blocked" else "") + x["title"])
    try: hb = time.time() - os.path.getmtime(os.path.join(WEB, "bridge.heartbeat"))
    except Exception: hb = None
    try:
        import providers; av = providers.available(probe=True)
    except Exception as e: av = []
    vc = {"pass": 0, "fail": 0}
    try:
        for l in open(os.path.join(WEB, "verdicts.jsonl")):
            vc[json.loads(l)["verdict"]] += 1
    except Exception: pass
    out = {"generated_at": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "agents": [
        {"name": "Telegram bridge", "role": "Command intake", "state": "online" if hb is not None and hb < 90 else "offline", "detail": "heartbeat %s" % ("none" if hb is None else "%ds ago" % hb)},
        {"name": "LLM providers", "role": "Provider router", "state": "online" if av else "offline", "detail": "available: " + (", ".join(av) or "none configured")}],
        "activity": [], "kanban": k, "verdicts": vc, "sources": {"tasks": "ok (%d)" % len(t["tasks"])}}
    json.dump(out, open(os.path.join(WEB, "status.json"), "w"), indent=1)
if __name__ == "__main__":
    while True:
        once()
        if os.environ.get("EMIT_ONCE"): break
        time.sleep(10)
