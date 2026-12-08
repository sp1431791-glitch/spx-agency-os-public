#!/usr/bin/env python3
"""Static file server for /tmp/sc plus a tiny run API for the flow engine.
POST /api/run  (body: flow JSON) -> runs app/flow/runner.py, returns its result.
GET  /api/last_run -> last run log JSON.
Everything else serves static files from /tmp/sc.
"""
import json, os, subprocess, sys, threading, time
import hmac, secrets, urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

AGENCY_APP = os.environ.get("AGENCY_APP", os.path.expanduser("~/agency_deploy/app"))
IG_QUEUE = os.path.join(AGENCY_APP, "tools", "ig_queue.py")
WEB_DIR = os.environ.get("AGENCY_WEB", "/tmp/sc")
RUNNER = os.path.join(AGENCY_APP, "flow", "runner.py")
LAST_RUN = os.path.join(AGENCY_APP, "flow", "last_run.json")
RUNS = os.path.join(AGENCY_APP, "flow", "runs.json")
SCHEDULES = os.path.join(AGENCY_APP, "flow", "schedules.json")
MIN_EVERY = 30
TMP_FLOW = "/tmp/flow_api_request.json"
MAX_BODY = 256 * 1024

# Sonic intake (owner's Android app): queues spoken task text as DRAFTS for owner review.
# Intake only: nothing here executes, sends or approves anything. Drafts are pulled into the
# private sandbox store by bridge/sonic_pull.py and wait for the owner as status "draft".
SONIC_KEY = os.environ.get("SONIC_INTAKE_KEY", "")
SONIC_QUEUE = os.path.join(os.environ.get("AGENCY_DATA", "/data"), "sonic_queue.jsonl")
SONIC_RL = {}
SONIC_RL_LOCK = threading.Lock()

def load_schedules():
    if not os.path.exists(SCHEDULES):
        return []
    try:
        with open(SCHEDULES) as fh:
            data = json.load(fh)
        return data if isinstance(data, list) else []
    except Exception:
        return []

def save_schedules(scheds):
    tmp = SCHEDULES + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(scheds, fh, indent=1, default=str)
    os.replace(tmp, SCHEDULES)

def append_run(entry):
    runs = []
    if os.path.exists(RUNS):
        try:
            with open(RUNS) as fh:
                runs = json.load(fh)
        except Exception:
            runs = []
    runs.insert(0, entry)
    tmp = RUNS + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(runs[:25], fh, indent=1, default=str)
    os.replace(tmp, RUNS)

def scheduler_loop():
    import datetime
    while True:
        try:
            scheds = load_schedules()
            now = time.time()
            changed = False
            for sch in scheds:
                if not sch.get("enabled"):
                    continue
                if now - float(sch.get("last_run") or 0) < float(sch.get("every") or 300):
                    continue
                try:
                    with open(TMP_FLOW, "w") as fh:
                        json.dump(sch["flow"], fh)
                    proc = subprocess.run([sys.executable, RUNNER, TMP_FLOW],
                                          capture_output=True, text=True, timeout=45)
                    log = []
                    if os.path.exists(LAST_RUN):
                        with open(LAST_RUN) as fh:
                            log = (json.load(fh).get("log") or [])[:60]
                    append_run({
                        "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "ok": not any(e.get("status") == "failed" for e in log) and proc.returncode == 0,
                        "ok_count": sum(1 for e in log if e.get("status") == "ok"),
                        "failed_count": sum(1 for e in log if e.get("status") == "failed"),
                        "skipped_count": 0,
                        "scheduled": sch.get("name"),
                        "log": log,
                    })
                except Exception:
                    pass
                sch["last_run"] = now
                changed = True
            if changed:
                save_schedules(scheds)
        except Exception:
            pass
        time.sleep(5)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=WEB_DIR, **kw)

    def _json(self, obj, code=200):
        body = json.dumps(obj, default=str).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _health(self):
        body = json.dumps({"ok": True, "service": "spx-agency-os"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _sonic_ok(self):
        if not SONIC_KEY:
            self._json({"error": "intake not configured"}, 503)
            return False
        auth = self.headers.get("Authorization", "")
        tok = auth[7:] if auth.startswith("Bearer ") else ""
        if not tok or not hmac.compare_digest(tok, SONIC_KEY):
            self._json({"error": "unauthorized"}, 401)
            return False
        return True

    def _sonic_limited(self, bucket, cap):
        now = time.time()
        with SONIC_RL_LOCK:
            w = [t for t in SONIC_RL.get(bucket, []) if now - t < 60]
            if len(w) >= cap:
                SONIC_RL[bucket] = w
                return True
            w.append(now)
            SONIC_RL[bucket] = w
        return False

    def _sonic_queue_read(self):
        items = []
        if os.path.exists(SONIC_QUEUE):
            try:
                with open(SONIC_QUEUE) as fh:
                    for ln in fh:
                        try:
                            items.append(json.loads(ln))
                        except Exception:
                            pass
            except Exception:
                pass
        return items

    def _sonic(self, path):
        if not self._sonic_ok():
            return
        client = self.client_address[0] if self.client_address else "unknown"
        if path == "/api/sonic/task":
            if self._sonic_limited("task:" + client, 10) or self._sonic_limited("task:*", 30):
                self._json({"error": "rate limited, retry in a minute"}, 429)
                return
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length <= 0 or length > 8192:
                self._json({"error": "bad body size"}, 400)
                return
            try:
                body = json.loads(self.rfile.read(length))
            except Exception:
                self._json({"error": "invalid JSON"}, 400)
                return
            task = str(body.get("task") or "").strip()
            if not task or len(task) > 1000:
                self._json({"error": "need task text (1-1000 chars)"}, 400)
                return
            item = {
                "id": "sonic-%d-%s" % (int(time.time() * 1000), secrets.token_hex(3)),
                "source": str(body.get("source") or "sonic")[:20],
                "lang": str(body.get("lang") or "hi")[:8],
                "task": task,
                "ts": str(body.get("ts") or "")[:40],
                "queued_at": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()),
            }
            try:
                os.makedirs(os.path.dirname(SONIC_QUEUE), exist_ok=True)
                with open(SONIC_QUEUE, "a") as fh:
                    fh.write(json.dumps(item, ensure_ascii=False) + "\n")
                    fh.flush()
                    os.fsync(fh.fileno())
            except Exception:
                self._json({"error": "queue write failed"}, 500)
                return
            try:
                items = self._sonic_queue_read()
                if len(items) > 500:
                    tmp = SONIC_QUEUE + ".tmp"
                    with open(tmp, "w") as fh:
                        for it in items[-500:]:
                            fh.write(json.dumps(it, ensure_ascii=False) + "\n")
                    os.replace(tmp, SONIC_QUEUE)
            except Exception:
                pass
            self._json({"status": "queued", "id": item["id"]})
            return
        # /api/sonic/drain: returns items after the caller's cursor; the caller stores its own
        # cursor, so a crash between drain and local insert never loses an item.
        if self._sonic_limited("drain:" + client, 60):
            self._json({"error": "rate limited, retry in a minute"}, 429)
            return
        after = ""
        try:
            after = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(self.path).query)).get("after", "")
        except Exception:
            after = ""
        items = self._sonic_queue_read()
        if after:
            items = [it for it in items if str(it.get("id", "")) > after]
        self._json({"items": items[-200:]})

    def do_GET(self):
        if self.path.split("?")[0] == "/health":
            return self._health()
        if self.path.split("?")[0].startswith("/api/sonic"):
            self._json({"error": "not found"}, 404)
            return
        if self.path.split("?")[0] == "/api/schedules":
            self._json({"schedules": load_schedules()})
            return
        if self.path.split("?")[0] == "/api/runs":
            if not os.path.exists(RUNS):
                self._json({"runs": []})
                return
            try:
                with open(RUNS) as fh:
                    self._json({"runs": json.load(fh)})
            except Exception:
                self._json({"runs": []})
            return
        if self.path.split("?")[0] == "/api/instagram/status":
            try:
                out = subprocess.run(["python3", IG_QUEUE, "list"], capture_output=True, text=True, timeout=15)
                self._json(json.loads(out.stdout.strip().splitlines()[-1]))
            except Exception as e:
                self._json({"error": str(e)}, 500)
            return
        if self.path.split("?")[0] == "/api/last_run":
            if not os.path.exists(LAST_RUN):
                self._json({"error": "no run recorded yet"}, 404)
                return
            with open(LAST_RUN) as fh:
                self._json(json.load(fh))
            return
        super().do_GET()

    def do_POST(self):
        path = self.path.split("?")[0]
        if path in ("/api/sonic/task", "/api/sonic/drain"):
            return self._sonic(path)
        if path in ("/api/schedule", "/api/schedule/delete"):
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length <= 0 or length > MAX_BODY:
                self._json({"error": "bad body size"}, 400)
                return
            try:
                body = json.loads(self.rfile.read(length))
            except Exception:
                self._json({"error": "invalid JSON"}, 400)
                return
            if path == "/api/schedule/delete":
                name = str(body.get("name") or "")
                scheds = [x for x in load_schedules() if x.get("name") != name]
                save_schedules(scheds)
                self._json({"ok": True, "schedules": scheds})
                return
            name = str(body.get("name") or "").strip()
            flow = body.get("flow")
            try:
                every = max(MIN_EVERY, int(body.get("every") or 300))
            except (TypeError, ValueError):
                every = 300
            if not name or not isinstance(flow, dict) or not flow.get("nodes"):
                self._json({"error": "need name and a flow with nodes"}, 400)
                return
            scheds = [x for x in load_schedules() if x.get("name") != name]
            entry = {"name": name, "every": every, "flow": flow, "enabled": True, "last_run": 0}
            scheds.append(entry)
            save_schedules(scheds)
            self._json({"ok": True, "schedule": entry})
            return
        if path == "/api/instagram":
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            if length <= 0 or length > MAX_BODY:
                self._json({"error": "bad body size"}, 400)
                return
            try:
                body = json.loads(self.rfile.read(length))
            except Exception:
                self._json({"error": "invalid JSON"}, 400)
                return
            cmd = ["python3", IG_QUEUE, "submit",
                   "--from", str(body.get("from") or "http")[:40],
                   "--action", str(body.get("action") or "")[:40],
                   "--target", str(body.get("target") or "")[:100],
                   "--note", str(body.get("note") or "")[:200]]
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
                line = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else "{}"
                self._json(json.loads(line), 200 if out.returncode == 0 else 403)
            except Exception as e:
                self._json({"error": str(e)}, 500)
            return
        if path != "/api/run":
            self._json({"error": "unknown endpoint"}, 404)
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY:
            self._json({"error": "bad body size"}, 400)
            return
        try:
            flow = json.loads(self.rfile.read(length))
        except Exception:
            self._json({"error": "invalid JSON"}, 400)
            return
        try:
            with open(TMP_FLOW, "w") as fh:
                json.dump(flow, fh)
            proc = subprocess.run(
                [sys.executable, RUNNER, TMP_FLOW],
                capture_output=True, text=True, timeout=45,
            )
        except subprocess.TimeoutExpired:
            self._json({"error": "run timed out (45s)"}, 504)
            return
        except Exception as exc:
            self._json({"error": "runner failed to start: %s" % exc}, 500)
            return
        result = {"exit": proc.returncode, "stdout": proc.stdout[-4000:], "stderr": proc.stderr[-2000:]}
        try:
            import shutil
            shutil.copy(LAST_RUN, os.path.join(WEB_DIR, "flow_last_run.json"))
        except Exception:
            pass
        if os.path.exists(LAST_RUN):
            try:
                with open(LAST_RUN) as fh:
                    result["run"] = json.load(fh)
            except Exception:
                pass
        try:
            import datetime
            run = result.get("run") or {}
            log = run.get("log") or []
            entry = {
                "ts": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "ok": not any(e.get("status") == "failed" for e in log) and proc.returncode == 0,
                "ok_count": sum(1 for e in log if e.get("status") == "ok"),
                "failed_count": sum(1 for e in log if e.get("status") == "failed"),
                "skipped_count": len(run.get("skipped") or []),
                "log": log[:60],
            }
            runs = []
            if os.path.exists(RUNS):
                try:
                    with open(RUNS) as fh:
                        runs = json.load(fh)
                except Exception:
                    runs = []
            runs.insert(0, entry)
            tmp = RUNS + ".tmp"
            with open(tmp, "w") as fh:
                json.dump(runs[:25], fh, indent=1, default=str)
            os.replace(tmp, RUNS)
        except Exception:
            pass
        self._json(result)

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    threading.Thread(target=scheduler_loop, daemon=True).start()
    ThreadingHTTPServer((os.environ.get("WEB_HOST", "127.0.0.1"), int(os.environ.get("WEB_PORT", "8899"))), Handler).serve_forever()
