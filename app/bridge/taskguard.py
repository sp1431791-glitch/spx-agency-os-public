#!/usr/bin/env python3
"""No-task-lost guard. Every TICK seconds, under the same .lock all writers use:
 1. validate tasks.json (parses, has 'tasks' list). If invalid or short: restore from journal, never silently.
 2. append every new or changed row to journal.jsonl (append-only, fsync). Rows are never removed from the journal.
 3. rolling validated backup every BACKUP_EVERY seconds (keep KEEP).
Honest limit: the journal trails writers by up to TICK seconds, so a crash inside one tick can lose that tick's rows.
Env AGENCY_WEB overrides the web dir (used by the tests)."""
import json, os, time, fcntl, hashlib, shutil, glob, sys
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc")
BK = os.environ.get("AGENCY_BACKUPS", os.path.expanduser("~/agency_deploy/data/backups"))
JR = os.environ.get("AGENCY_JOURNAL", os.path.expanduser("~/agency_deploy/data/journal.jsonl"))
TICK = int(os.environ.get("GUARD_TICK", "15")); BACKUP_EVERY = int(os.environ.get("GUARD_BACKUP", "300")); KEEP = 24
P = os.path.join(WEB, "tasks.json")
def h(r): return hashlib.sha1(json.dumps(r, sort_keys=True).encode()).hexdigest()[:16]
def key(r): return (r.get("id"), r.get("role"), str(r.get("title")))  # id+role+title: stable while a task runs (started/status change), distinct across id reuse
def read_journal():
    """latest version of each journal row id->row, plus every distinct key"""
    last = {}; keys = {}
    if os.path.exists(JR):
        for ln in open(JR):
            try: e = json.loads(ln)
            except Exception: continue
            r = e["row"]; last[(e["gen"], r.get("id"))] = r; keys[key(r)] = r
    return keys
def valid(p):
    try:
        d = json.load(open(p)); t = d["tasks"] if isinstance(d, dict) else d
        return isinstance(t, list) and all(isinstance(x, dict) for x in t), d
    except Exception: return False, None
def atomic(d):
    tmp = P + ".guard.tmp"; json.dump(d, open(tmp, "w"), indent=1); os.replace(tmp, P)
def restore(d):
    """add every journaled row whose key is missing; keep original id in orig_id when the id is taken."""
    t = d["tasks"] if isinstance(d, dict) else d
    have = {key(x) for x in t}; ids = {x.get("id") for x in t}; nid = max([i for i in ids if isinstance(i, int)] + [0]) + 1; n = 0
    for k, r in read_journal().items():
        if k in have: continue
        if any(x.get("id") == r.get("id") and x.get("role") == r.get("role") for x in t): continue  # same task already present with edited fields (e.g. title change); journal copy is stale, restoring it loops a new id every restore

        if r.get('status') in ('doing','todo','claimed') and (r.get('role'), str(r.get('title'))) in {(x.get('role'), str(x.get('title'))) for x in t}: continue  # in-flight snapshot of a row that already exists
        r = dict(r)
        if r.get("id") in ids: r["orig_id"] = r.get("id"); r["id"] = nid; nid += 1
        r["restored_by_guard"] = time.strftime("%F %T"); t.append(r); ids.add(r["id"]); n += 1
    return n
def tick(last_backup):
    os.makedirs(os.path.dirname(JR), exist_ok=True); os.makedirs(BK, exist_ok=True)
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        ok, d = valid(P); msg = None
        if not ok:
            # restore from newest valid backup first, then fill from journal
            bk = sorted(glob.glob(BK + "/tasks-*.json"))
            d = {"tasks": []}
            for b in reversed(bk):
                v, dd = valid(b)
                if v: d = dd if isinstance(dd, dict) else {"tasks": dd}; break
            if os.path.exists(P): shutil.copy(P, P + ".corrupt_" + time.strftime("%H%M%S"))
            n = restore(d); atomic(d); msg = f"RESTORED invalid tasks.json: +{n} from journal"
        else:
            if isinstance(d, list): d = {"tasks": d}
            jk = read_journal(); t = d["tasks"]
            if any(k not in {key(x) for x in t} and not (r.get('status') in ('doing','todo','claimed') and (r.get('role'), str(r.get('title'))) in {(x.get('role'), str(x.get('title'))) for x in t}) for k, r in jk.items()):  # journal knows rows the file lacks
                n = restore(d); atomic(d); msg = f"RESTORED short tasks.json: +{n} rows from journal"
        t = d["tasks"]
        seen = {}
        if os.path.exists(JR):
            for ln in open(JR):
                try: e = json.loads(ln)
                except Exception: continue
                seen[e["k"]] = e["h"]
        new = 0
        with open(JR, "a") as j:
            for r in t:
                k = "|".join(map(str, key(r))); hh = h({a: b for a, b in r.items() if a not in ("restored_by_guard",)})
                if seen.get(k) != hh:
                    j.write(json.dumps({"ts": time.strftime("%F %T"), "k": k, "h": hh, "gen": 0, "row": r}) + "\n"); new += 1
            j.flush(); os.fsync(j.fileno())
        if time.time() - last_backup >= BACKUP_EVERY and valid(P)[0]:
            shutil.copy(P, f"{BK}/tasks-{time.strftime('%Y%m%d-%H%M%S')}.json")
            for old in sorted(glob.glob(BK + "/tasks-*.json"))[:-KEEP]: os.remove(old)
            last_backup = time.time()
    return msg, new, last_backup
if __name__ == "__main__":
    lb = 0
    while True:
        try:
            msg, new, lb = tick(lb)
            if msg: print(time.strftime("%F %T"), msg, flush=True); open(os.path.join(WEB, "GUARD_ALERT.txt"), "a").write(time.strftime("%F %T ") + msg + "\n")
        except Exception as e: print("guard error", type(e).__name__, e, flush=True)
        if os.environ.get("GUARD_ONCE"): break
        time.sleep(TICK)
