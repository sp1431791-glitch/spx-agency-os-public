"""Owner review of finished drafts. list_rows is read-only paged. set_status writes under the shared .lock, atomically,
and appends to an append-only journal FIRST (data/review_journal.jsonl). Allowed moves: review -> accepted | owner_rejected (and back to review).
Nothing is sent anywhere by accepting. Statuses used by no other code, so scorecard counts are not distorted."""
import json, os, time, fcntl, re
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc")
JRN = os.environ.get("REVIEW_JOURNAL", os.path.expanduser("~/agency_deploy/data/review_journal.jsonl"))
OK = {"accepted", "owner_rejected", "review"}
def _load(): return json.load(open(os.path.join(WEB, "tasks.json")))
def _flags(txt):
    try:
        import sys; sys.path.insert(0, os.path.expanduser("~/agency_deploy/app/tools")); import principles_check as pc; return pc.check(txt)
    except Exception: return []
def _quality(k, txt):
    q = []
    if k.get("complete") is False: q.append("output cut off")
    if len(txt.strip()) < 60: q.append("very short")
    if "UNVERIFIED" in txt.upper() and "could not verify" not in txt.lower(): q.append("unverified, no gap list")
    if str(k.get("title", "")).startswith("RECOVERED"): q.append("recovered row, title lost")
    return q
def list_rows(offset=0, limit=20, role="", status="review", q="", flagged=False):
    T = _load()["tasks"]; out = []
    for k in T:
        if not isinstance(k, dict): continue
        if status and k.get("status") != status: continue
        if role and k.get("role") != role: continue
        if q and q.lower() not in (str(k.get("title", "")) + str(k.get("role", ""))).lower(): continue
        out.append(k)
    total = len(out); roles = sorted({k.get("role") for k in T if isinstance(k, dict) and k.get("role")})
    rows = []
    for k in out[offset:offset + limit]:
        txt = ""
        try: txt = open(os.path.join(WEB, k["output"])).read()[:1500] if k.get("output") else ""
        except Exception: pass
        body = txt.split("\n\n", 1)[-1][:400]
        fl = _flags(txt); ql = _quality(k, txt)
        if flagged and not fl and not ql: continue
        rows.append({"id": k["id"], "role": k.get("role"), "title": str(k.get("title"))[:160], "status": k.get("status"), "preview": body, "principles": [f["flag"] for f in fl], "quality": ql, "finished": k.get("finished")})
    counts = {}
    for k in T:
        if isinstance(k, dict): counts[k.get("status")] = counts.get(k.get("status"), 0) + 1
    return {"total": total, "rows": rows, "roles": roles, "counts": counts}
def set_status(ids, status, who="owner"):
    if status not in OK: return {"ok": False, "error": "bad status"}
    ids = [int(i) for i in ids][:200]
    if not ids: return {"ok": False, "error": "no ids"}
    os.makedirs(os.path.dirname(JRN), exist_ok=True)
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        d = _load(); by = {k["id"]: k for k in d["tasks"] if isinstance(k, dict) and "id" in k}
        todo = [i for i in ids if i in by and by[i].get("status") in OK]
        with open(JRN, "a") as j:  # journal first
            for i in todo: j.write(json.dumps({"ts": time.strftime("%F %T"), "id": i, "role": by[i].get("role"), "from": by[i].get("status"), "to": status, "who": who}) + "\n")
            j.flush(); os.fsync(j.fileno())
        for i in todo: by[i]["status"] = status; by[i]["reviewed_at"] = time.strftime("%F %T")
        tmp = os.path.join(WEB, "tasks.json.tmp"); json.dump(d, open(tmp, "w"), indent=1); os.replace(tmp, os.path.join(WEB, "tasks.json"))
    return {"ok": True, "changed": len(todo), "skipped": len(ids) - len(todo)}
