#!/usr/bin/env python3
"""Self-recovery (auto-heal): keeps every agency service alive and the package healthy. Local only (no ports).
Every 30 s:
  - worker.heartbeat older than 90 s (or process gone) -> restart worker.
  - any watched service gone (phone_server, stream_server, dashdata, tg_center, ctl_server, council_server, taskguard, realwork) -> restart it.
  - tunnel: ssh forward gone -> relaunch, parse new host, rewrite CURRENT_LINK.txt. Public URL not 200 -> same recovery.
  - upgrader v1 (every 600 s) and upgrader2 (every 3600 s) restarted when they exit.
Every 10 min: run tests/selftest.py on the live package; pass -> save a last-good snapshot (code only: bridge, tools, providers, roles, web html); fail -> restore the snapshot and log it.
Every 30 min: safe retry — tasks blocked by a transient provider failure are re-queued, at most 2 auto-retries each.
All events go to health.jsonl (the error log). Honest limit: a full sandbox restart kills this supervisor too; the external 5-min watchdog recovers the whole stack then.
Usage: supervisor.py   (env AGENCY_WEB, AGENCY_APP, WORKER_CONCURRENCY, SELF_CAP)"""
import json, os, re, shutil, subprocess, sys, time, urllib.request, fcntl
APP = os.environ.get("AGENCY_APP", os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); ROOT = os.path.dirname(APP); WEB = os.environ.get("AGENCY_WEB", APP + "/web")
SNAP = os.environ.get("SNAP_DIR", os.path.expanduser("~/.spx_last_good")); CODE = ["app/bridge", "app/tools", "app/roles", "app/providers.py", "app/providers.json", "tests"]
LINK = os.path.expanduser("~/agency_deploy/CURRENT_LINK.txt"); TUNLOG = "/tmp/tun.log"
now = lambda: time.strftime("%Y-%m-%d %H:%M:%S")
def log(**k): open(WEB + "/health.jsonl", "a").write(json.dumps(dict(ts=now(), **k)) + "\n")
def start(name, args, extra_env=None):
    env = dict(os.environ, AGENCY_APP=APP, AGENCY_WEB=WEB); env.update(extra_env or {})
    return subprocess.Popen([sys.executable] + args, cwd=APP, env=env, stdout=open("/tmp/%s.log" % name, "a"), stderr=subprocess.STDOUT, start_new_session=True)
def alive(pat):
    me = str(os.getpid())
    try:
        for pid in os.listdir("/proc"):
            if not pid.isdigit() or pid == me: continue
            try:
                with open("/proc/%s/cmdline" % pid, "rb") as f: cmd = f.read().replace(b"\0", b" ").decode("utf-8", "ignore")
            except Exception: continue
            if pat in cmd: return True
    except Exception: pass
    return False
def selftest():
    r = subprocess.run([sys.executable, ROOT + "/tests/selftest.py"], capture_output=True, text=True, timeout=300, env=dict(os.environ, AGENCY_APP=APP, AGENCY_WEB=WEB)); return "ALL PASS" in r.stdout, (r.stdout + r.stderr)[-250:]
def snapshot():
    shutil.rmtree(SNAP, ignore_errors=True)
    for c in CODE:
        s = ROOT + "/" + c; d = SNAP + "/" + c; os.makedirs(os.path.dirname(d), exist_ok=True)
        (shutil.copytree(s, d, ignore=shutil.ignore_patterns("__pycache__")) if os.path.isdir(s) else shutil.copy(s, d))
    for f in os.listdir(WEB):
        if f.endswith(".html") and not f.startswith("_"): os.makedirs(SNAP + "/web", exist_ok=True); shutil.copy(WEB + "/" + f, SNAP + "/web/" + f)
def restore():
    for c in CODE:
        s = SNAP + "/" + c; d = ROOT + "/" + c
        if not os.path.exists(s): continue
        if os.path.isdir(s): shutil.rmtree(d, ignore_errors=True); shutil.copytree(s, d)
        elif os.path.isfile(s):
            try: shutil.copy(s, d)
            except OSError: pass
    if os.path.isdir(SNAP + "/web"):
        for f in os.listdir(SNAP + "/web"):
            src = SNAP + "/web/" + f
            if os.path.isfile(src):
                try: shutil.copy(src, WEB + "/" + f)
                except OSError: pass
WATCH = {  # name -> (match pattern, args, extra env)
    "web_server": ("web_server.py", ["web_server.py"], None),
    "phone_server": ("phone_server.py", ["bridge/phone_server.py"], {"PHONE_PORT": "8897"}),
    "stream_server": ("stream_server.py", ["bridge/stream_server.py"], None),
    "dashdata": ("dashdata.py", ["bridge/dashdata.py"], None),
    "tg_center": ("tg_center.py", ["bridge/tg_center.py"], None),
    "ctl_server": ("ctl_server.py", ["bridge/ctl_server.py"], None),
    "council_server": ("council_server.py", ["bridge/council_server.py"], None),
    "taskguard": ("taskguard.py", ["bridge/taskguard.py"], None),
    "realwork": ("realwork.py", ["bootcamp/realwork.py"], None),
}
def tun_host():
    try:
        txt = open(TUNLOG).read(); txt = re.sub(r"\x1b\[[0-9;]*m", "", txt)
        h = re.findall(r"[a-z0-9]+\.app\.lhr\.life", txt); return h[-1] if h else None
    except Exception: return None
def link_host():
    try:
        m = re.search(r"[a-z0-9]+\.app\.lhr\.life", open(LINK).read()); return m.group(0) if m else None
    except Exception: return None
def write_link(host):
    tok = open(os.path.expanduser("~/.phone_view_token")).read().strip()
    open(LINK, "w").write("https://%s/v/%s/\n" % (host, tok))
def url_ok(url):
    try: return urllib.request.urlopen(url, timeout=10).getcode() == 200
    except Exception: return False
def tunnel_start():
    subprocess.Popen(["ssh", "-o", "StrictHostKeyChecking=accept-new", "-o", "ServerAliveInterval=30", "-o", "ExitOnForwardFailure=yes", "-R", "80:127.0.0.1:8897", "nokey@localhost.run"], stdout=open(TUNLOG, "w"), stderr=subprocess.STDOUT, start_new_session=True)
def tunnel_heal():
    """auto-detect rotation/crash; restart ssh if needed; rewrite CURRENT_LINK.txt. Returns event or None."""
    ok_ssh = alive("nokey@localhost.run"); cur = open(LINK).read().strip() if os.path.exists(LINK) else ""
    if ok_ssh and cur and url_ok(cur): return None
    h = tun_host()
    if ok_ssh and h and h != link_host():
        write_link(h)
        if url_ok(open(LINK).read().strip()): log(event="tunnel_url_auto_updated", host=h); return "rotated"
    if ok_ssh: subprocess.run(["pkill", "-f", "nokey@localhost.run"]); time.sleep(2)
    tunnel_start(); time.sleep(14); h = tun_host()
    if h:
        write_link(h)
        if url_ok(open(LINK).read().strip()): log(event="tunnel_restarted", host=h); return "restarted"
    log(event="tunnel_heal_FAILED", detail="ssh up but public URL not 200" if h else "no host in tun.log")
    return "failed"
TRANSIENT = ("provider failure", "timed out", "rate limit", "429", "503")
def safe_retry():
    """re-queue tasks blocked by transient provider errors; max 2 auto-retries each; everything under the shared .lock, atomic write, journaled by taskguard."""
    p = os.path.join(WEB, "tasks.json"); n = 0
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        try: d = json.load(open(p))
        except Exception: return 0  # taskguard owns corrupt-file recovery
        for t in d.get("tasks", []):
            if t.get("status") != "blocked": continue
            note = str(t.get("note", "")).lower()
            if not any(x in note for x in TRANSIENT): continue
            if int(t.get("auto_retries", 0)) >= 2: continue
            t["auto_retries"] = int(t.get("auto_retries", 0)) + 1; t["status"] = "doing"; t.pop("claimed", None)
            t["note"] = "auto-retry %d/2 after transient block (%s)" % (t["auto_retries"], (t.get("note") or "")[:80]); n += 1
        if n:
            tmp = p + ".sup.tmp"; json.dump(d, open(tmp, "w"), indent=1); os.replace(tmp, p)
    return n
def main():
    procs = {"worker": None, "upgrader": None, "upgrader2": None}; last_test = 0; last_retry = 0; st_proc = None; st_started = 0
    while True:
        hb = WEB + "/worker.heartbeat"; age = time.time() - os.path.getmtime(hb) if os.path.exists(hb) else 1e9
        p = procs["worker"]
        if p is None or p.poll() is not None or age > 90:
            if p and p.poll() is None: p.kill()
            procs["worker"] = start("worker", ["bridge/worker.py"]); log(event="worker_restart", heartbeat_age_s=round(min(age, 99999)))
        u = procs["upgrader"]
        if os.environ.get("UPGRADER", "1") == "1" and (u is None or u.poll() is not None) and not alive("upgrader.py loop"):
            procs["upgrader"] = start("upgrader", ["bridge/upgrader.py", "loop", "600"]); log(event="upgrader_start")
        u2 = procs["upgrader2"]
        if os.environ.get("UPGRADER", "1") == "1" and (u2 is None or u2.poll() is not None) and not alive("upgrader2.py loop"):
            procs["upgrader2"] = start("upgrader2", ["bridge/upgrader2.py", "loop", "3600"]); log(event="upgrader2_start")
        for name, (pat, args, env) in WATCH.items():
            if not alive(pat):
                start(name, args, env); log(event="service_restart", service=name, reason="process not found")
        try:
            ev = tunnel_heal()
            if ev == "failed": log(event="alert", detail="tunnel could not be healed this cycle; external watchdog will retry")
        except Exception as e: log(event="tunnel_heal_error", detail=str(e)[:200])
        if time.time() - last_retry > 1800:
            last_retry = time.time()
            try:
                n = safe_retry()
                if n: log(event="safe_retry", requeued=n)
            except Exception as e: log(event="safe_retry_error", detail=str(e)[:200])
        if st_proc is None and time.time() - last_test > int(os.environ.get("SELFTEST_EVERY", "600")):
            st_proc = subprocess.Popen([sys.executable, ROOT + "/tests/selftest.py"], cwd=APP, env=dict(os.environ, AGENCY_APP=APP, AGENCY_WEB=WEB), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, start_new_session=True); st_started = time.time()
        if st_proc is not None and (st_proc.poll() is not None or time.time() - st_started > 330):
            if st_proc.poll() is None:
                st_proc.kill(); ok, tail = False, "selftest timeout 330s"
            else:
                try: out = st_proc.stdout.read() if st_proc.stdout else ""
                except Exception: out = ""
                ok, tail = "ALL PASS" in out, out[-250:]
            st_proc = None; last_test = time.time()
            if ok: snapshot(); log(event="selftest_pass_snapshot_saved")
            elif os.path.isdir(SNAP): restore(); log(event="selftest_FAIL_restored_last_good", tail=str(tail).replace("\n", " "))
            else: log(event="selftest_FAIL_no_snapshot_yet", tail=str(tail).replace("\n", " "))
        time.sleep(30)
if __name__ == "__main__": main()
