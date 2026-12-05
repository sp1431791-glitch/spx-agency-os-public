#!/usr/bin/env python3
"""Real bottleneck report from tasks.json: run time per task (finished - started), queue, blocked reasons, provider split, idle roles. No estimates."""
import json, os, sys, time, collections, statistics
WEB = os.environ.get("AGENCY_WEB", "/srv/web"); T = json.load(open(WEB + "/tasks.json"))["tasks"]; R = [r["id"] for r in json.load(open(WEB + "/roster.json"))["roster"]]
f = lambda s: time.mktime(time.strptime(s, "%Y-%m-%d %H:%M:%S"))
dur = []
for k in T:
    if k.get("started") and k.get("finished") and k["status"] in ("review", "done", "rejected"):
        try: dur.append((f(k["finished"]) - f(k["started"]), k))
        except Exception: pass
dur.sort(key=lambda x: -x[0]); out = []
st = collections.Counter(k["status"] for k in T); out.append("tasks %d: %s" % (len(T), dict(st)))
if dur:
    v = [d for d, _ in dur]; out.append("run time of %d finished tasks: median %.0fs, mean %.0fs, max %.0fs" % (len(v), statistics.median(v), statistics.mean(v), max(v)))
    out.append("slowest 5: " + "; ".join("#%d %s %.0fs (%s)" % (k["id"], k.get("role"), d, (k.get("provider") or "")[:22]) for d, k in dur[:5]))
    byp = collections.defaultdict(list)
    for d, k in dur: byp[(k.get("provider") or "?").split(":")[0]].append(d)
    out.append("by provider (n, median s): " + ", ".join("%s %d, %.0f" % (p, len(x), statistics.median(x)) for p, x in byp.items()))
    byr = collections.defaultdict(list)
    for d, k in dur: byr[k.get("role")].append(d)
    out.append("slowest roles by median: " + ", ".join("%s %.0fs" % (r, statistics.median(x)) for r, x in sorted(byr.items(), key=lambda a: -statistics.median(a[1]))[:5]))
bl = collections.Counter(("429 rate limit" if "429" in (k.get("note") or "") else "402 payment/quota" if "402" in (k.get("note") or "") else "policy/other") for k in T if k["status"] == "blocked")
out.append("blocked %d by cause: %s" % (sum(bl.values()), dict(bl)))
busy = {k.get("role") for k in T if k["status"] in ("doing", "todo")}
idle = [r for r in R if r not in busy]; out.append("roles with no open task now: %d of %d: %s" % (len(idle), len(R), ", ".join(idle)))
q = [k for k in T if k["status"] == "doing" and k.get("claimed") is None]; out.append("doing but not claimed by a worker: %d" % len(q))
print("\n".join(out))
