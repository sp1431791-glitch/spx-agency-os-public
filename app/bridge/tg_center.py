#!/usr/bin/env python3
"""SPX Agency Telegram command center. Owner-only by numeric id. Reads the same backend files as the web dashboard (tasks.json, roster_state.json,
dashdata.json, approvals.json). Real data only; unknown stays UNKNOWN. Never sends external messages: Approve means wording accepted, not sent."""
import json, os, sys, time, re, fcntl, urllib.request, urllib.parse, hashlib
sys.path.insert(0, os.path.dirname(__file__)); import approvals as AP
OWNER = int(os.environ.get("TG_OWNER_CHAT", "0"))
TOKF = os.path.expanduser("~/.spx_telegram_token"); WEB = "/tmp/sc"; ST = os.path.join(WEB, "tg_state.json"); PAGE = 6
def now(): return time.strftime("%Y-%m-%d %H:%M:%S")
def J(f, d=None):
    try: return json.load(open(os.path.join(WEB, f)))
    except Exception: return d
def api(m, **kw):
    r = urllib.request.Request("https://api.telegram.org/bot%s/%s" % (open(TOKF).read().strip(), m), urllib.parse.urlencode(kw).encode())
    return json.load(urllib.request.urlopen(r, timeout=60))
def state():
    return J("tg_state.json", {"seen": {}, "last_notify": {}, "report_day": "", "mid": None, "offset": 0})
def save(s): json.dump(s, open(ST + ".tmp", "w")); os.replace(ST + ".tmp", ST)
TS = {"todo": "QUEUED", "doing": "RUNNING", "review": "FINISHED-AWAITING-REVIEW", "blocked": "BLOCKED", "rejected": "REJECTED-BY-VERIFIER", "canceled": "CANCELLED", "done": "COMPLETED"}
AS = {"active": "WORKING", "idle": "IDLE", "review": "WAITING", "blocked": "BLOCKED", "error": "ERROR", "offline": "OFFLINE"}
def tasks(): return (J("tasks.json", {"tasks": []}) or {}).get("tasks", [])
def roles(): return (J("roster_state.json", {}) or {}).get("roles", [])
def agent_rows():
    out = []
    for rid, v in (roles().items() if isinstance(roles(), dict) else roles()): out.append((rid, AS.get(v.get("state"), "UNKNOWN"), (v.get("detail") or "")[:70]))
    return out
def age_s(path):
    try: return time.time() - os.path.getmtime(os.path.join(WEB, path))
    except Exception: return None
def health():
    d = J("dashdata.json", {}) or {}; sv = d.get("services") or []; bad = [s["name"] for s in sv if not s.get("ok")]
    a = age_s("dashdata.json"); stale = a is None or a > 120
    st = "OFFLINE" if a is None else ("DEGRADED" if (bad or stale) else "ONLINE")
    return st, sv, bad, stale, d
def card():
    st, sv, bad, stale, d = health(); T = tasks(); c = {}
    for k in T: c[k["status"]] = c.get(k["status"], 0) + 1
    A = agent_rows(); ac = {}
    for _, s, _ in A: ac[s] = ac.get(s, 0) + 1
    pend = [x for x in (J("approvals.json", {"approvals": []})["approvals"]) if x.get("status") == "awaiting_owner_approval"]
    cur = [k for k in T if k["status"] == "doing"][-1:]
    L = ["SPX AGENCY  %s" % st, "Health: %d of %d checks ok%s" % (len(sv) - len(bad), len(sv), (" | failing: " + ", ".join(bad)) if bad else ""),
         "Agents: %d total | WORKING %d | IDLE %d | WAITING %d | BLOCKED %d | OFFLINE %d | UNKNOWN %d | ERROR %d" % (len(A), *(ac.get(x, 0) for x in ("WORKING", "IDLE", "WAITING", "BLOCKED", "OFFLINE", "UNKNOWN", "ERROR"))),
         "Projects: NOT TRACKED (board has tasks only)",
         "Tasks: %d | running %d | queued %d | finished-awaiting-review %d | blocked %d | rejected %d | cancelled %d | owner-completed 0" % (len(T), c.get("doing", 0), c.get("todo", 0), c.get("review", 0), c.get("blocked", 0), c.get("rejected", 0), c.get("canceled", 0)),
         "Approvals waiting: %d" % len(pend),
         "Now: " + (("#%d %s: %s" % (cur[0]["id"], cur[0].get("role", "?"), cur[0]["title"][:70])) if cur else "nothing running"),
         "Data time: %s%s" % ((d or {}).get("generated", "UNKNOWN"), "  DATA MAY BE OUTDATED" if stale else "")]
    return "\n".join(L)
def kb(rows): return json.dumps({"inline_keyboard": [[{"text": t, "callback_data": c} for t, c in r] for r in rows]})
def _live_url():
    """freshest tunnel domain straight from the tunnel log (rotates), falling back to CURRENT_LINK.txt"""
    try:
        tok = open(os.path.expanduser("~/.phone_view_token")).read().strip()
        lg = re.sub(r"\x1b\[[0-9;]*m", "", open("/tmp/tun.log", errors="ignore").read())
        m = re.findall(r"([a-z0-9]+\.app\.lhr\.life) tunneled", lg)
        if m and tok: return "https://%s/v/%s/command.html" % (m[-1], tok)
    except Exception: pass
    try:
        u = open(os.path.expanduser("~/agency_deploy/CURRENT_LINK.txt")).read().strip()
        return (u.rstrip("/") + "/command.html") if u.startswith("https://") else None
    except Exception: return None
class _MainKb:
    def __str__(self):
        u = _live_url(); first = [{"text": "LIVE DASHBOARD", "url": u}] if u else [{"text": "LIVE DASHBOARD", "callback_data": "d"}]
        first.append({"text": "REFRESH", "callback_data": "d"})
        rows = [[("AGENTS", "ag:0"), ("PROJECTS", "pr")], [("TASKS", "tk:0"), ("COMPLETED", "cp:0")], [("ALERTS", "al"), ("APPROVAL CENTER", "ap")], [("DAILY REPORT", "rp"), ("SYSTEM HEALTH", "hl")]]
        return json.dumps({"inline_keyboard": [first] + [[{"text": t, "callback_data": c} for t, c in r] for r in rows]})
MAIN = _MainKb()
def nav(prefix, page, total):
    r = []
    if page > 0: r.append(("< Prev", "%s:%d" % (prefix, page - 1)))
    if (page + 1) * PAGE < total: r.append(("Next >", "%s:%d" % (prefix, page + 1)))
    return [r] if r else []
def back(extra=()): return kb(list(extra) + [[("DASHBOARD", "d")]])
def view_agents(p, filt=None):
    A = [a for a in agent_rows() if not filt or a[1] == filt]; s = A[p * PAGE:(p + 1) * PAGE]
    tx = "AGENTS%s (%d)\n" % (" " + filt if filt else "", len(A)) + "\n".join("%s | %s\n   %s" % (i, st, dt or "no current task") for i, st, dt in s)
    return tx, back(nav("ag", p, len(A)))
def tl(k): return "#%d [%s] %s | %s\n   %s" % (k["id"], TS.get(k["status"], "UNKNOWN"), k.get("role", "unassigned"), k.get("provider", "no model yet"), k["title"][:90])
def view_tasks(p, sts=("doing", "todo", "blocked"), name="TASKS"):
    T = [k for k in tasks() if k["status"] in sts][::-1]; s = T[p * PAGE:(p + 1) * PAGE]
    pre = {"TASKS": "tk", "COMPLETED": "cp"}[name]
    return "%s (%d)\n" % (name, len(T)) + ("\n".join(tl(k) for k in s) or "none"), back(nav(pre, p, len(T)))
def view_completed(p):
    tx, k = view_tasks(p, ("review", "done"), "COMPLETED")
    return tx.replace("COMPLETED", "FINISHED (model output, UNVERIFIED, none owner-accepted)", 1), k
def view_alerts():
    T = tasks(); b = [k for k in T if k["status"] == "blocked"]; st, sv, bad, stale, d = health(); L = []
    if bad: L.append("SERVICES DOWN: " + ", ".join(bad))
    if stale: L.append("CONNECTION LOST / DATA MAY BE OUTDATED. Last update: %s" % d.get("generated", "UNKNOWN"))
    if b:
        L.append("%d blocked tasks, e.g.:" % len(b)); L += ["#%d %s" % (k["id"], (k.get("output") or k.get("block") or "blocked")[:70].replace("\n", " ")) for k in b[-4:]]
    return "ALERTS\n" + ("\n".join(L) or "none"), back()
def view_health():
    st, sv, bad, stale, d = health(); return "SYSTEM HEALTH: %s\n" % st + "\n".join("%s %s" % ("OK  " if s.get("ok") else "DOWN", s["name"]) for s in sv) + "\nSystem: cpu %s%% ram %s%% disk %s%% (from dashdata)" % tuple((d.get("sys") or {}).get(x, "?") for x in ("cpu", "ram", "disk")), back()
def pend():
    return [x for x in J("approvals.json", {"approvals": []})["approvals"] if x.get("status") == "awaiting_owner_approval"]
def view_approvals():
    P = pend()
    if not P: return "APPROVAL CENTER\nNo approvals waiting. (Nothing is ever sent without your approval.)", back()
    rows = [[("%s %s" % (a["id"], (a.get("title") or a.get("kind") or "")[:20]), "ad:" + a["id"])] for a in P[:6]]
    return "APPROVAL CENTER: %d waiting" % len(P), back(rows)
def view_ad(aid):
    a = next((x for x in pend() if x["id"] == aid), None)
    if not a: return "Card not found or already decided.", back()
    h = AP.chash(a); tx = "APPROVAL %s\nAction: %s\nAgent: %s\nTo: %s\nRisk: %s\nReason: %s\nIf approved: wording accepted, NOTHING is sent automatically.\n---\n%s\nhash %s" % (a["id"], a.get("kind", "draft message"), a.get("role", a.get("agent", "UNKNOWN")), a.get("to_phone", "UNKNOWN"), a.get("risk", "UNKNOWN"), a.get("reason", "not given"), a.get("text", "")[:900], h)
    return tx, kb([[("APPROVE", "aa:%s:%s" % (aid, h)), ("REJECT", "ar:%s:%s" % (aid, h))], [("CANCEL", "ap")]])
def report():
    T = tasks(); today = time.strftime("%Y-%m-%d"); n = [k for k in T if str(k.get("created", k.get("finished", ""))).startswith(today)]; c = {}
    for k in T:
        if str(k.get("finished", ""))[:10] == today: c[k["status"]] = c.get(k["status"], 0) + 1
    st, sv, bad, stale, d = health()
    return "DAILY REPORT %s (recorded data only)\nStatus now: %s\nTasks created today: %d\nTasks finished today by status: %s\nBlocked now: %d | approvals waiting: %d\nNot tracked: projects, revenue, client outcomes." % (today, st, len(n), json.dumps(c) if c else "none recorded", sum(1 for k in T if k["status"] == "blocked"), len(pend())), back()
def view_projects():
    try: ps = json.load(open(os.path.join(WEB, "projects.json")))["projects"]
    except Exception: return "PROJECTS\nproject list file not readable (projects.json). Nothing invented."
    T = tasks(); L = ["PROJECTS (counts come from the board; 'written' means a model produced output, not tested)"]
    for p in ps:
        xs = [k for k in T if any(k["title"].startswith(m) for m in p["match"])] if p["match"] else []
        c = {}
        for k in xs: c[k["status"]] = c.get(k["status"], 0) + 1
        L.append("\n%s  %s\nStatus: %s\nTasks: %d total | running %d | written-awaiting-review %d | paused %d | blocked %d\n%s" % (p["id"], p["name"], p["status"], len(xs), c.get("doing", 0), c.get("review", 0), c.get("paused", 0), c.get("blocked", 0), p["note"]))
    return "\n".join(L)[:3900]
def dash(): return card(), MAIN
def view(cb):
    p = cb.split(":")
    if cb == "d": return dash()
    if p[0] == "ag": return view_agents(int(p[1]))
    if p[0] == "tk": return view_tasks(int(p[1]))
    if p[0] == "cp": return view_completed(int(p[1]))
    if cb == "pr": return view_projects(), back()
    if cb == "al": return view_alerts()
    if cb == "ap": return view_approvals()
    if cb == "rp": return report()
    if cb == "hl": return view_health()
    if p[0] == "ad": return view_ad(p[1])
    if p[0] in ("vy", "vn"):
        t = PENDING.pop(p[1], None)
        if not t: return "Expired. Please send again.", back()
        if p[0] == "vn": return "Cancelled. Nothing saved.", back()
        nid, err = add_task(t); return ("Task #%d added from your voice note: %s\nIt only drafts. Anything that sends or publishes needs your approval card." % (nid, t[:200])) if nid else err, back()
    if p[0] in ("aa", "ar"):
        r = AP.decide(p[1], "approve" if p[0] == "aa" else "reject", p[2], who="owner-telegram-%d" % OWNER)
        return "%s: %s" % (p[1], r.get("status") or r.get("error")), back()
    return "Unknown action.", back()
def send(text, markup=None):
    kw = {"chat_id": OWNER, "text": text[:3900]}
    if markup: kw["reply_markup"] = markup
    return api("sendMessage", **kw)
VD = os.path.expanduser("~/agency_deploy/voice"); VOICES = {"ceo": "en_GB-alba-medium", "ops": "en_US-amy-medium", "hi": "hi_IN-priyamvada-medium"}
def say(text, voice="ceo"):
    """Voice AFTER the text, never instead of it. Local Piper (GPL, personal use). Failure is silent: text already went."""
    import subprocess, uuid, mimetypes
    try:
        w = "/tmp/v_%s.wav" % uuid.uuid4().hex[:8]; o = w[:-4] + ".ogg"
        subprocess.run([VD + "/v/bin/python", "-m", "piper", "-m", "%s/models/%s.onnx" % (VD, VOICES[voice]), "-f", w], input=text[:400].encode(), capture_output=True, timeout=60, check=True)
        subprocess.run(["/opt/instinct/media/bin/ffmpeg", "-y", "-loglevel", "error", "-i", w, "-c:a", "libopus", "-b:a", "32k", o], timeout=30, check=True)
        b = uuid.uuid4().hex; data = open(o, "rb").read()
        body = (("--%s\r\nContent-Disposition: form-data; name=\"chat_id\"\r\n\r\n%d\r\n--%s\r\nContent-Disposition: form-data; name=\"voice\"; filename=\"v.ogg\"\r\nContent-Type: audio/ogg\r\n\r\n" % (b, OWNER, b)).encode() + data + ("\r\n--%s--\r\n" % b).encode())
        rq = urllib.request.Request("https://api.telegram.org/bot%s/sendVoice" % open(TOKF).read().strip(), body, {"Content-Type": "multipart/form-data; boundary=" + b})
        r = json.load(urllib.request.urlopen(rq, timeout=60)); os.remove(w); os.remove(o); return r.get("ok")
    except Exception as e: print("voice failed", type(e).__name__, flush=True); return False
def spoken(tx):
    return " ".join(l for l in tx.split("\n")[:4]).replace("|", ",").replace("#", "number ")[:300]
def handle_cmd(t):
    c = t.split()[0].split("@")[0].lower()
    m = {"/start": "d", "/dashboard": "d", "/status": "d", "/agents": "ag:0", "/projects": "pr", "/tasks": "tk:0", "/completed": "cp:0", "/alerts": "al", "/approvals": "ap", "/report": "rp", "/health": "hl"}
    if c in m: return view(m[c])
    if c == "/active": return view_agents(0, "WORKING")
    if c == "/idle": return view_agents(0, "IDLE")
    if c in ("/quote", "/quotenew"):
        body = t.split(None, 1)[1] if len(t.split(None, 1)) > 1 else ""
        if len(body) < 8: return "Usage: /quote <customer enquiry text>. Use /quotenew to start a fresh enquiry. Drafts only; nothing is sent to the customer.", MAIN
        if SECRET.search(body): return "That looks like a secret. Not processed.", MAIN
        try:
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "quote")); import flow as QF
            r = QF.process(body, reset=(c == "/quotenew"))
        except Exception as e: return "Quote tool error: %s" % str(e)[:120], MAIN
        if r["status"] == "need_info": return "Need more details to quote. Ask the customer:\n" + r["ask"] + "\n\n(Send their answer with /quote. Known so far: %s)" % json.dumps(r["fields"], ensure_ascii=False), MAIN
        return "QUOTE DRAFT (card %s, SAMPLE rate card, not sent). Review in /approvals:\n\n%s" % (r["card"], r["text"][:3000]), kb([[("OPEN APPROVALS", "ap")]])
    if c == "/revoke":
        parts = t.split()
        if len(parts) < 2: return "Usage: /revoke C-0001", MAIN
        try:
            import connect_requests as CR; ok, m = CR.revoke(parts[1][:12])
        except Exception as e: return "Revoke error: %s" % str(e)[:80], MAIN
        return m, MAIN
    if c == "/connect":
        parts = t.split(None, 2)
        if len(parts) < 2: return "Usage: /connect <https link> [name]. Adds a connection REQUEST. Nothing is used until you approve it in /approvals. Never put passwords or keys here.", MAIN
        try:
            import connect_requests as CR
            r, err = CR.add(parts[1], parts[2] if len(parts) > 2 else None)
        except Exception as e: return "Connect tool error: %s" % str(e)[:100], MAIN
        if err: return err, MAIN
        return "Connection request %s: %s (%s). Waiting for your approval in /approvals. Nothing is used before that." % (r["id"], r["name"], r["kind"]), kb([[("OPEN APPROVALS", "ap")]])
    if c == "/help": return "Commands: /connect /quote /quotenew /dashboard /status /agents /active /idle /projects /tasks /completed /alerts /approvals /report /health. Plain text (8+ chars) goes to the task board. Never send keys here, use a vault link.", MAIN
    return None
SECRET = re.compile(r'\d{6,}:[A-Za-z0-9_-]{30,}|(?i:password|passwd|api[_ -]?key|secret|token|otp|cvv)\s*[:=]|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20}')
_rec = []
def add_task(text):
    global _rec; _rec = [x for x in _rec if time.time() - x < 600]
    if SECRET.search(text): return None, "That looks like a secret. Not saved. Use a vault link, and revoke it if real."
    if len(text.strip()) < 8: return None, "too short (8+ characters)"
    if len(_rec) >= 10: return None, "rate limit: 10 tasks per 10 minutes"
    _rec.append(time.time())
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); p = os.path.join(WEB, "tasks.json"); t = json.load(open(p)); nid = max(k["id"] for k in t["tasks"]) + 1
        t["tasks"].append({"id": nid, "title": text.strip()[:300], "status": "todo", "created": now(), "source": "telegram-owner", "from": "owner"}); json.dump(t, open(p + ".tmp", "w")); os.replace(p + ".tmp", p)
    return nid, None
def on_message(m, s):
    if (m.get("chat") or {}).get("id") != OWNER or (m.get("from") or {}).get("id") != OWNER:
        print("ignored message from chat id", (m.get("chat") or {}).get("id"), flush=True); return
    t = m.get("text")
    if m.get("voice") or m.get("audio"):
        return on_voice(m, s)
    if not t: send("text only please"); return
    if t.startswith("/"):
        r = handle_cmd(t); r = r or ("unknown command. /help", MAIN)
        send(*r)
        if t.split()[0].split("@")[0].lower() in ("/dashboard", "/status", "/start", "/report"): say(spoken(r[0]), "ceo")
        return
    nid, err = add_task(t); send(("Added as task #%d. Output will be unverified model output." % nid) if nid else err)
PENDING = {}
def on_voice(m, s):
    import subprocess, uuid
    print("voice-in received, seconds", (m.get("voice") or m.get("audio") or {}).get("duration"), flush=True)
    v = m.get("voice") or m.get("audio")
    if (v.get("duration") or 0) > 120: send("Voice note too long (max 2 min)."); return
    try:
        fi = api("getFile", file_id=v["file_id"])["result"]; f = "/tmp/in_%s.ogg" % uuid.uuid4().hex[:8]
        urllib.request.urlretrieve("https://api.telegram.org/file/bot%s/%s" % (open(TOKF).read().strip(), fi["file_path"]), f)
        txt = subprocess.run([VD + "/v/bin/python", VD + "/transcribe.py", f], capture_output=True, timeout=110, text=True).stdout.strip(); os.remove(f)
    except Exception as e: print("voice-in failed", type(e).__name__, flush=True); send("Could not read the voice note. Please send it as text."); return
    if not txt: send("I heard nothing clear. Send again or type it."); return
    if SECRET.search(txt): send("Voice note looks like it contains a secret. NOT saved. Use a vault link."); return
    print("voice-in ok, transcript chars", len(txt), flush=True)
    k = uuid.uuid4().hex[:6]; PENDING[k] = txt; [PENDING.pop(x) for x in list(PENDING)[:-20] if x != k]
    send("I heard (speech-to-text, may have mistakes):\n\n%s\n\nMake this a task?" % txt, kb([[("YES, make task", "vy:" + k), ("NO", "vn:" + k)]]))
SEEN_CB = []
def on_callback(q, s):
    if (q.get("from") or {}).get("id") != OWNER or ((q.get("message") or {}).get("chat") or {}).get("id") != OWNER:
        print("ignored callback from", (q.get("from") or {}).get("id"), flush=True); return
    if q["id"] in SEEN_CB: return
    SEEN_CB.append(q["id"]); del SEEN_CB[:-200]
    try: tx, mk = view(q.get("data", ""))
    except Exception as e: tx, mk = "Could not read data: %s" % type(e).__name__, back()
    try: api("answerCallbackQuery", callback_query_id=q["id"])
    except Exception: pass
    try: api("editMessageText", chat_id=OWNER, message_id=q["message"]["message_id"], text=tx[:3900], reply_markup=mk)
    except Exception as e:
        if "not modified" not in str(getattr(e, "read", lambda: b"")() or e): print("edit err", type(e).__name__, flush=True)
def notify(s):
    """Dedupe by event key + cooldown. Only real changes."""
    T = tasks(); seen = s["seen"]; ev = []
    for k in T:
        key = str(k["id"]); old = seen.get(key)
        if old is not None and old != k["status"] and k.get("source") == "telegram-owner": ev.append("Task #%d (yours) now %s: %s" % (k["id"], TS.get(k["status"], k["status"]), k["title"][:60]))
        seen[key] = k["status"]
    bl = sum(1 for k in T if k["status"] == "blocked"); st, sv, bad, stale, d = health()
    cond = {"down": ("SYSTEM ISSUE: " + ", ".join(bad)) if bad else None, "blocked": ("BLOCKED tasks now %d (was %s)" % (bl, s.get("bl"))) if s.get("bl") is not None and bl > s["bl"] else None, "appr": ("%d approval(s) waiting. /approvals" % len(pend())) if pend() else None}
    s["bl"] = bl
    for kx, msg in cond.items():
        if msg and time.time() - s["last_notify"].get(kx + msg[:20], 0) > 1800: ev.append(msg); s["last_notify"][kx + msg[:20]] = time.time()
    if ev: send("\n".join(ev[:6])); say(spoken("\n".join(ev[:2])), "ops")
    if time.strftime("%H:%M") >= "21:00" and s.get("report_day") != time.strftime("%Y-%m-%d"):
        s["report_day"] = time.strftime("%Y-%m-%d"); send(*report())
    save(s)
def run():
    s = state(); last = 0; first = not s["seen"]
    while True:
        try:
            r = api("getUpdates", offset=s["offset"], timeout=20, allowed_updates=json.dumps(["message", "callback_query"]))
            for u in r.get("result", []):
                s["offset"] = u["update_id"] + 1
                try:
                    if u.get("message"): on_message(u["message"], s)
                    if u.get("callback_query"): on_callback(u["callback_query"], s)
                except Exception as e: print("handle error", type(e).__name__, flush=True)
                save(s)
            if time.time() - last > 60:
                last = time.time()
                if first:
                    for k in tasks(): s["seen"][str(k["id"])] = k["status"]
                    first = False; save(s)
                else:
                    notify(s)
                    try:
                        import connect_requests as CR
                        for m in CR.sync(): send(m)
                    except Exception as e: print("connect sync error", type(e).__name__, flush=True)
        except Exception as e: print("poll error", type(e).__name__, flush=True); time.sleep(8)
if __name__ == "__main__":
    # carry over the old offset so old updates are not replayed
    if not os.path.exists(ST):
        try: save({"seen": {}, "last_notify": {}, "report_day": "", "mid": None, "offset": J("telegram_offset.json")["o"]})
        except Exception: pass
    run()
