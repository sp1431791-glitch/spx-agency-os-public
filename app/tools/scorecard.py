#!/usr/bin/env python3
"""Role scorecard (flag only, never fires or edits anyone). Idea from the three-strikes pattern, rebuilt here with our own data.
Bad run: status blocked/rejected, audit_final says failed, or complete is False. Soft mark: retried or escalated.
Flag: 2 bad runs in a row = WATCH, 3 in a row = REVIEW (a human looks). Counts only recorded tasks; no guesses."""
import json, os, time, collections
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc")
def bad(t): return t.get("status") in ("blocked", "rejected") or str(t.get("audit_final", "")).startswith("failed") or t.get("complete") is False
def build():
    T = json.load(open(WEB + "/tasks.json"))["tasks"]; R = json.load(open(WEB + "/roster.json"))["roster"]
    by = collections.defaultdict(list)
    for t in T:
        if t.get("role") and t.get("status") not in ("doing", "todo", "backlog", "canceled"): by[t["role"]].append(t)
    rows = []
    for r in R:
        ks = sorted(by.get(r["id"], []), key=lambda k: str(k.get("finished") or k.get("created") or ""))
        streak = 0
        for k in reversed(ks):
            if bad(k): streak += 1
            else: break
        soft = sum(1 for k in ks if k.get("retried") or k.get("escalated"))
        flag = "REVIEW" if streak >= 3 else "WATCH" if streak == 2 else "ok"
        rows.append(dict(id=r["id"], name=r["name"], dept=r["dept"], runs=len(ks), bad=sum(1 for k in ks if bad(k)), streak=streak, soft=soft, flag=flag,
                         last_bad=[k["id"] for k in ks if bad(k)][-3:]))
    pl = {}
    try:
        for ln in open(WEB + "/principles_log.jsonl"):
            j = json.loads(ln); d = pl.setdefault(j["role"], [0, 0]); d[0] += 1; d[1] += 1 if j["flags"] else 0
    except Exception: pass
    for r in rows: r["p_checked"], r["p_flagged"] = pl.get(r["id"], [0, 0])
    rows.sort(key=lambda x: (-x["streak"], -x["bad"], x["id"]))
    return dict(generated=time.strftime("%Y-%m-%d %H:%M:%S"), rule="2 bad runs in a row = WATCH, 3 = REVIEW. Flag only; nobody is changed automatically.", roles=rows)
if __name__ == "__main__":
    d = build(); p = WEB + "/scorecard.json"; tmp = p + ".tmp"; json.dump(d, open(tmp, "w"), indent=1); os.replace(tmp, p)
    print(sum(1 for r in d["roles"] if r["flag"] != "ok"), "flagged of", len(d["roles"]))
