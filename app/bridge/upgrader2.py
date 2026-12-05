#!/usr/bin/env python3
"""Upgrader v2 (weakness-driven, back to back). Each cycle: measure -> pick the worst real weakness -> make ONE change in a temp copy ->
re-measure -> keep only if the TRAIN score strictly improves AND the HOLD-OUT score does not drop -> else roll back. Every cycle is logged with before/after.
Weakness 1 now: keyword routing accuracy on tests/routing_set.json (even rows = train, odd rows = hold-out, so a change that only memorises a train case is caught).
Internal only: edits bridge/ceo.py keyword lists. No network, no spend. Usage: upgrader2.py [max_cycles]"""
import json, os, re, sys, time, importlib.util, py_compile, shutil
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); WEB = os.environ.get("AGENCY_WEB", APP + "/web"); LP = WEB + "/upgrade_log.jsonl"
CEO = APP + "/bridge/ceo.py"; SET = json.load(open(APP + "/tests/routing_set.json"))
TRAIN = SET[0::2]; HOLD = SET[1::2]; STOP = set("the and for with that this from your you are our how what why who into then than make write draft list give need want please about over under some one two three five ten new its can will".split())
now = lambda: time.strftime("%Y-%m-%d %H:%M:%S")
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def score(m, rows):
    miss = []; ok = 0
    for t, e in rows:
        r = m.pick(t)[0]
        if r == e: ok += 1
        else: miss.append((t, e, r))
    return ok, miss
def propose(m, t, exp):
    allkw = set().union(*[m.words(v) for v in m.KW.values()]); w = [x for x in sorted(m.words(t)) if x not in allkw and x not in STOP and len(x) >= 4]
    return w[:2]
def apply_kw(src, role, add):
    pat = re.compile(r'("%s":\s*")([^"]*)(")' % re.escape(role)); return pat.sub(lambda g: g.group(1) + g.group(2) + " " + " ".join(add) + g.group(3), src, 1)
def cycle(n):
    cur = load(CEO, "ceo_cur"); tr0, miss = score(cur, TRAIN); ho0, _ = score(cur, HOLD)
    if not miss: return None
    for t, exp, got in miss:
        add = propose(cur, t, exp)
        if not add: continue
        src = apply_kw(open(CEO).read(), exp, add); tmp = "/tmp/ceo_stage_%d.py" % os.getpid(); open(tmp, "w").write(src)
        try: py_compile.compile(tmp, doraise=True); st = load(tmp, "ceo_stage"); tr1, _ = score(st, TRAIN); ho1, _ = score(st, HOLD)
        except Exception as e: continue
        keep = tr1 > tr0 and ho1 >= ho0
        ent = {"ts": now(), "id": "v2-%d" % n, "kind": "routing-keywords", "title": "weakness: keyword router missed '%s' (wanted %s, got %s). change: add %s to %s" % (t[:60], exp, got, add, exp),
               "before": {"train_correct": "%d/%d" % (tr0, len(TRAIN)), "holdout_correct": "%d/%d" % (ho0, len(HOLD))}, "after": {"train_correct": "%d/%d" % (tr1, len(TRAIN)), "holdout_correct": "%d/%d" % (ho1, len(HOLD))},
               "result": "KEPT" if keep else "ROLLED BACK", "check": "keep only if train improves and hold-out does not drop"}
        if keep: shutil.copy(CEO, CEO + ".bak"); open(CEO, "w").write(src)
        open(LP, "a").write(json.dumps(ent) + "\n"); return ent
    return "nochange"
def run(mx):
    for n in range(mx):
        r = cycle(int(time.time()) % 100000 + n)
        if r is None: print("no train misses left"); break
        if r == "nochange": print("no usable change"); break
        print(r["result"], r["title"][:90], r["before"], "->", r["after"])
    cur = load(CEO, "ceo_final"); print("final keyword router: train %d/%d, holdout %d/%d, all %d/%d" % (score(cur, TRAIN)[0], len(TRAIN), score(cur, HOLD)[0], len(HOLD), score(cur, SET)[0], len(SET)))
if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "loop":
        sec = int(sys.argv[2]) if len(sys.argv) > 2 else 3600
        while True: run(10); time.sleep(sec)
    else:
        run(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
