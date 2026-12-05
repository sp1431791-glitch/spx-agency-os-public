#!/usr/bin/env python3
"""Self-study queue: gives an idle role a real study task built from an installed skill that matches its allow-list.
Honest limits: tasks are model-written notes (unverified), capped (SELF_CAP open at once, one per role) so free providers are not flooded."""
import json, os, re, time, fcntl, random
WEB = os.environ.get("AGENCY_WEB", "/srv/web"); APP = os.environ.get("AGENCY_APP", "/app")
CAP = int(os.environ.get("SELF_CAP", "3"))
def queue(allow, skills):
    p = os.path.join(WEB, "tasks.json")
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); t = json.load(open(p)); ks = t["tasks"]
        open_self = [k for k in ks if k["title"].startswith("SELF-STUDY") and k["status"] in ("doing", "todo")]
        if len(open_self) >= CAP: return 0
        busy = {k.get("role") for k in ks if k["status"] in ("doing", "todo") and k.get("role")}
        done_names = {k["title"] for k in ks}
        roles = [r["id"] for r in json.load(open(os.path.join(WEB, "roster.json")))["roster"] if r["id"] not in busy and r["id"] not in ("ceo", "site-builder") and r["id"] in allow]
        random.shuffle(roles); n = 0
        for r in roles[: CAP - len(open_self)]:
            cand = [s for s in skills if any(a in "/".join(s.lower().split("/")[-2:]) for a in allow[r])]
            cand = [s for s in cand if ("SELF-STUDY (%s): read skill %s" % (r, s)) not in " ".join(x[:200] for x in done_names)]
            if not cand: continue
            s = random.choice(cand)
            ks.append({"id": max([k["id"] for k in ks] + [0]) + 1, "title": "SELF-STUDY (%s): read skill %s and write 5 short checklist rules for the %s role, plus 1 mistake to avoid" % (r, s, r), "role": r, "status": "doing", "dispatched_by": "selfstudy", "created": time.strftime("%Y-%m-%d %H:%M:%S")}); n += 1
        if n: (lambda tmp: (json.dump(t, open(tmp, "w"), indent=1), os.replace(tmp, p)))(p + ".tmp%d" % os.getpid())
        return n
