"""Add tasks to the board safely: shared lock, atomic replace, next id. Usage: enqueue.py role "title" [role "title" ...]  Prints new ids."""
import json, os, sys, fcntl, time
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc")
def add(items, by="owner-request"):
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); p = os.path.join(WEB, "tasks.json"); t = json.load(open(p)); ids = []
        for role, title in items:
            nid = max(k["id"] for k in t["tasks"]) + 1
            t["tasks"].append({"id": nid, "title": title, "role": role, "status": "doing", "dispatched_by": by, "created": time.strftime("%Y-%m-%d %H:%M:%S")}); ids.append(nid)
        tmp = p + ".tmp%d" % os.getpid()
        with open(tmp, "w") as f: json.dump(t, f, indent=1); f.flush(); os.fsync(f.fileno())
        os.replace(tmp, p)
    return ids
if __name__ == "__main__":
    a = sys.argv[1:]; print(add(list(zip(a[0::2], a[1::2]))))
