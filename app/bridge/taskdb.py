"""Cold archive for finished tasks (SQLite, WAL, indexed). Why: tasks.json is rewritten whole on every change and every process loads it whole.
At 100k rows that is ~76 MB, ~1 s per write and ~460 MB RAM per process (measured). So tasks.json keeps only the hot set (open tasks + newest KEEP
finished ones, ids never reused because the newest ids stay) and everything older lives here. Safe by design: copy into the DB first, verify, then
shrink the JSON atomically, all under the same .lock every writer already takes. Nothing is deleted; INSERT OR REPLACE keeps the DB idempotent."""
import json, os, sqlite3, fcntl, time
HOME = os.path.expanduser("~/agency_deploy")
DBP = os.environ.get("TASKDB", HOME + "/data/tasks.db")
FINAL = ("review", "done", "rejected", "canceled")
def conn():
    os.makedirs(os.path.dirname(DBP), exist_ok=True)
    c = sqlite3.connect(DBP, timeout=30); c.execute("pragma journal_mode=wal"); c.execute("pragma synchronous=normal")
    c.execute("create table if not exists tasks(id integer primary key, role text, status text, created text, finished text, data text)")
    c.execute("create index if not exists ix_tasks_status on tasks(status, id)"); c.execute("create index if not exists ix_tasks_role on tasks(role, status, id)")
    return c
def archive(web, keep=3000, slack=500):
    """Move old finished tasks out of tasks.json. Returns number moved (0 when the hot file is still small)."""
    p = os.path.join(web, "tasks.json")
    with open(os.path.join(web, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        t = json.load(open(p)); ks = t["tasks"]
        if len(ks) <= keep + slack: return 0
        newest = {k["id"] for k in sorted(ks, key=lambda k: k["id"])[-keep:]}
        old = [k for k in ks if k["id"] not in newest and k.get("status") in FINAL]
        if not old: return 0
        c = conn()
        c.executemany("insert or replace into tasks(id,role,status,created,finished,data) values(?,?,?,?,?,?)",
                      [(k["id"], k.get("role"), k.get("status"), k.get("created"), k.get("finished"), json.dumps(k)) for k in old]); c.commit()
        ids = [k["id"] for k in old]
        got = c.execute("select count(*) from tasks where id in (%s)" % ",".join("?" * len(ids)), ids).fetchone()[0] if len(ids) < 900 else sum(
            c.execute("select count(*) from tasks where id in (%s)" % ",".join("?" * len(ids[i:i + 800])), ids[i:i + 800]).fetchone()[0] for i in range(0, len(ids), 800))
        if got != len(ids): raise RuntimeError("archive verify failed: %d of %d" % (got, len(ids)))
        gone = set(ids); t["tasks"] = [k for k in ks if k["id"] not in gone]
        tmp = p + ".tmp%d" % os.getpid()
        with open(tmp, "w") as f: json.dump(t, f, indent=1); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, p); return len(old)
def counts():
    """{'status': {...}, 'total': n} of the ARCHIVE only."""
    c = conn(); st = dict(c.execute("select status,count(*) from tasks group by status").fetchall())
    return {"status": st, "total": sum(st.values())}
def by_role(role, limit=200):
    c = conn(); return [json.loads(r[0]) for r in c.execute("select data from tasks where role=? order by id desc limit ?", (role, limit))]
def page(status=None, limit=50, before_id=None):
    q = "select data from tasks where 1=1"; a = []
    if status: q += " and status=?"; a.append(status)
    if before_id: q += " and id<?"; a.append(before_id)
    q += " order by id desc limit ?"; a.append(min(int(limit), 500))
    return [json.loads(r[0]) for r in conn().execute(q, a)]
