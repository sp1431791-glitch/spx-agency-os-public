#!/usr/bin/env python3
"""Instagram request queue: Hermes/agency submit, gate validates, agent executes.
Commands: submit --from X --action A [--target T] [--note N]
          list [--status S] | status --id N
          take | complete --id N --result R | fail --id N --reason R
Gate is always called WITHOUT holding the queue lock (gate locks the same file)."""
import json, sys, os, fcntl, time, argparse, subprocess

SC = "/tmp/sc"
QUEUE = os.path.join(SC, "ig_queue.json")
LOCK = os.path.join(SC, ".lock")
GATE = os.path.expanduser("~/agency_deploy/app/tools/ig_gate.py")
ACTION_GATE = {"follow": ["follow-check"], "post_photo": ["check"], "post_reel": ["check"]}

def load(p, d):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d

def save_atomic(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w") as f: json.dump(obj, f, indent=1)
    os.replace(tmp, p)

def gate(args):
    r = subprocess.run(["python3", GATE] + args, capture_output=True, text=True, timeout=25)
    try: return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return r.returncode, {"raw": r.stdout[-300:], "err": r.stderr[-300:]}

def locked(fn):
    with open(LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        q = load(QUEUE, {"requests": []})
        out = fn(q)
        save_atomic(QUEUE, q)
        return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["submit", "list", "status", "take", "complete", "fail"])
    ap.add_argument("--from", dest="src", default="unknown")
    ap.add_argument("--action", default="")
    ap.add_argument("--target", default="")
    ap.add_argument("--note", default="")
    ap.add_argument("--id", type=int, default=0)
    ap.add_argument("--status", default="")
    ap.add_argument("--result", default="")
    ap.add_argument("--reason", default="")
    a = ap.parse_args()

    if a.cmd == "submit":
        pol = load(os.path.join(SC, "ig_policy.json"), {})
        if a.action in set(pol.get("forbidden_actions", [])) or a.action not in ACTION_GATE:
            print(json.dumps({"submitted": False, "reason": "action '%s' not permitted by policy" % a.action})); sys.exit(3)
        rc, g = gate(ACTION_GATE[a.action])
        def add(q):
            rid = max((r.get("id", 0) for r in q["requests"]), default=0) + 1
            q["requests"].append({"id": rid, "from": a.src[:40], "action": a.action, "target": a.target[:100],
                "note": a.note[:200], "status": "queued", "ts": time.time(),
                "gate_at_submit": g, "result": "", "done_ts": 0})
            return rid
        rid = locked(add)
        print(json.dumps({"submitted": True, "id": rid, "gate_at_submit": g})); return

    if a.cmd == "list":
        q = load(QUEUE, {"requests": []})
        out = [r for r in q["requests"] if not a.status or r.get("status") == a.status]
        print(json.dumps({"count": len(out), "requests": out[-50:]})); return

    if a.cmd == "status":
        for r in load(QUEUE, {"requests": []})["requests"]:
            if r.get("id") == a.id: print(json.dumps(r)); return
        print(json.dumps({"error": "no such id"})); sys.exit(3)

    if a.cmd == "take":
        queued = [r for r in load(QUEUE, {"requests": []})["requests"] if r.get("status") == "queued"]
        if not queued:
            print(json.dumps({"take": False, "reason": "queue empty"})); sys.exit(3)
        cid = queued[0]["id"]
        rc, g = gate(ACTION_GATE[queued[0]["action"]])
        def mark(q):
            for r in q["requests"]:
                if r.get("id") == cid and r.get("status") == "queued":
                    r["gate_at_take"] = g
                    if rc == 0 and g.get("allowed", True):
                        r["status"] = "in_flight"; return ("take", r)
                    if "halted" in str(g.get("reasons", "")):
                        r["status"] = "blocked"; return ("blocked", r)
                    return ("wait", r)
            return ("gone", None)
        kind, r = locked(mark)
        if kind == "take": print(json.dumps({"take": True, "request": r})); return
        if kind == "blocked": print(json.dumps({"take": False, "blocked": r})); sys.exit(3)
        if kind == "wait": print(json.dumps({"take": False, "reason": "gate not allowing now", "gate": g})); sys.exit(3)
        print(json.dumps({"take": False, "reason": "request changed state"})); sys.exit(3)

    # complete / fail
    def fin(q):
        for r in q["requests"]:
            if r.get("id") == a.id:
                r["status"] = "done" if a.cmd == "complete" else "failed"
                r["result"] = (a.result or a.reason)[:300]; r["done_ts"] = time.time()
                return r
        return None
    r = locked(fin)
    if r: print(json.dumps({"ok": True, "request": r})); return
    print(json.dumps({"error": "no such id"})); sys.exit(3)

if __name__ == "__main__": main()
