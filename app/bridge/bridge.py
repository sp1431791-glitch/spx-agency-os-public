#!/usr/bin/env python3
"""Telegram command bridge. Long-polls getUpdates with its OWN bot token (never share a token with another poller).
Only the allow-listed chat id is obeyed. It records tasks/verdicts; it never sends outreach, calls or payments.
Commands: /help /status /funnel /roles /tasks /task <role-id|-> <title> /done <id> [lesson] ; plain text = backlog card ; 'haan CODE' / 'nahi CODE' = approval verdict."""
import json, os, sys, time, fcntl, urllib.request, urllib.parse
WEB = os.environ.get("AGENCY_WEB", "/srv/web")
BASE = os.environ.get("TELEGRAM_API_BASE", "https://api.telegram.org")
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
ALLOWED = {x.strip() for x in os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "").split(",") if x.strip()}
def jl(n, default):
    try: return json.load(open(os.path.join(WEB, n)))
    except Exception: return default
def js(n, v):
    pth = os.path.join(WEB, n); tmp = pth + ".tmp%d" % os.getpid(); json.dump(v, open(tmp, "w"), indent=1); os.replace(tmp, pth)
def api(method, **p):
    req = urllib.request.Request("%s/bot%s/%s" % (BASE, TOKEN, method), json.dumps(p).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))
def say(chat, text): api("sendMessage", chat_id=chat, text=text[:3800])
def now(): return time.strftime("%Y-%m-%d %H:%M:%S")
def write_state(t):
    st = {k["role"]: {"state": "active", "detail": k["title"]} for k in t["tasks"] if k["status"] == "doing" and k.get("role")}
    for k in t["tasks"]:
        if k["status"] == "review" and k.get("role") and k["role"] not in st: st[k["role"]] = {"state": "review", "detail": "waiting for review: " + k["title"]}
    js("roster_state.json", {"generated_at": now(), "roles": st})
def handle(text):
    t = jl("tasks.json", {"tasks": []}); roles = {r["id"] for r in jl("roster.json", {"roster": []})["roster"]}
    w = text.strip().split(None, 2); c = w[0].lower() if w else ""
    if c in ("/start", "/help"): return "Commands: /status /funnel /roles /tasks /task <role-id or -> <title> /done <id> [lesson] /approve <id> [note] /reject <id> <reason> (for tasks in review). Plain text adds a backlog card. 'haan CODE' / 'nahi CODE' answers an approval card. I never send messages/calls as you from here."
    if c == "/status":
        n = {s: sum(1 for k in t["tasks"] if k["status"] == s) for s in ("todo", "doing", "done")}
        return "Tasks todo %d / doing %d / done %d. Bridge up. Roles defined: %d." % (n["todo"], n["doing"], n["done"], len(roles))
    if c == "/funnel":
        f = jl("funnel.json", None)
        return "No funnel data yet." if not f else "Leads %s, approved %s, replies %s, meetings %s, paid %s (target only, real counts)." % (f["leads_found"], f["contacts_approved"], f["replies"], f["meetings"], f["paid_clients"])
    if c == "/roles": return ", ".join(sorted(roles))
    if c == "/tasks": return "\n".join("#%s [%s] %s %s" % (k["id"], k["status"], k.get("role") or "-", k["title"]) for k in t["tasks"][-15:]) or "No tasks."
    if c == "/task":
        if len(w) < 3: return "Use: /task <role-id or -> <title>"
        role = None if w[1] == "-" else w[1]
        if role and role not in roles: return "Unknown role. /roles lists them."
        i = max([k["id"] for k in t["tasks"]] + [0]) + 1
        t["tasks"].append({"id": i, "role": role, "title": w[2], "status": "doing" if role else "todo", "started": now(), "source": "telegram"})
        js("tasks.json", t); write_state(t); return "Task #%d created (%s)." % (i, "doing" if role else "backlog")
    if c == "/done":
        try: i = int(w[1])
        except Exception: return "Use: /done <id> [lesson]"
        ks = [k for k in t["tasks"] if k["id"] == i]
        if not ks: return "No such task."
        ks[0]["status"] = "done"; ks[0]["finished"] = now(); js("tasks.json", t); write_state(t)
        if len(w) > 2: open(os.path.join(WEB, "learning.jsonl"), "a").write(json.dumps({"ts": now(), "role": ks[0].get("role"), "task": ks[0]["title"], "lesson": w[2]}) + "\n")
        return "Task #%d done." % i
    if c in ("/approve", "/reject"):
        try: i = int(w[1])
        except Exception: return "Use: %s <id> <reason>" % c
        ks = [k for k in t["tasks"] if k["id"] == i]
        if not ks: return "No such task."
        if ks[0]["status"] != "review": return "Task #%d is %s, not in review." % (i, ks[0]["status"])
        why = w[2] if len(w) > 2 else ""
        if c == "/reject" and not why: return "A reject needs a reason (it becomes the lesson)."
        ok = c == "/approve"; ks[0]["status"] = "done" if ok else "rejected"; ks[0]["finished"] = now(); js("tasks.json", t); write_state(t)
        v = {"ts": now(), "task_id": i, "role": ks[0].get("role"), "task": ks[0]["title"], "verdict": "pass" if ok else "fail", "reason": why, "provider": ks[0].get("provider"), "skills": ks[0].get("skills_used")}
        open(os.path.join(WEB, "verdicts.jsonl"), "a").write(json.dumps(v) + "\n")
        if why: open(os.path.join(WEB, "learning.jsonl"), "a").write(json.dumps({"ts": now(), "role": v["role"], "task": v["task"], "lesson": why}) + "\n")
        return "Task #%d %s. Verdict logged." % (i, "approved" if ok else "rejected")
    if c in ("haan", "nahi") and len(w) > 1:
        a = jl("approvals.json", {"verdicts": []}); a["verdicts"].append({"ts": now(), "code": w[1].upper(), "verdict": c}); js("approvals.json", a)
        return "Recorded %s for %s. (Recording only: the executor still checks the card.)" % (c, w[1].upper())
    if text.startswith("/"): return "Unknown command. /help"
    i = max([k["id"] for k in t["tasks"]] + [0]) + 1
    t["tasks"].append({"id": i, "role": None, "title": text.strip()[:300], "status": "todo", "started": now(), "source": "telegram"}); js("tasks.json", t)
    return "Added backlog card #%d." % i
def main():
    if not TOKEN or not ALLOWED: sys.exit("TELEGRAM_BOT_TOKEN and TELEGRAM_ALLOWED_CHAT_IDS required")
    off = 0
    while True:
        open(os.path.join(WEB, "bridge.heartbeat"), "w").write(now())
        try:
            r = api("getUpdates", offset=off, timeout=25)
            for u in r.get("result", []):
                off = u["update_id"] + 1; m = u.get("message") or {}
                cid = str((m.get("chat") or {}).get("id", "")); txt = m.get("text")
                if not txt: continue
                if cid not in ALLOWED: print("ignored chat", cid, flush=True); continue
                with open(os.path.join(WEB, '.lock'), 'w') as lk:
                    fcntl.flock(lk, fcntl.LOCK_EX); reply = handle(txt)
                say(cid, reply)
        except Exception as e:
            print("poll error", type(e).__name__, e, flush=True); time.sleep(5)
        if os.environ.get("BRIDGE_ONCE"): return
if __name__ == "__main__": main()
