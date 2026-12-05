#!/usr/bin/env python3
"""SPX Agency Telegram bot. Requested by the owner in his 9:38 AM 2026-12-01 WhatsApp voice note (new Telegram bot connected by token); chat-id lock per main relay. Locked to ONE chat id; every other chat/user is ignored silently.
Talks only to api.telegram.org with the bot token read from a 0600 file (never printed, never logged). No public commands.
Free text from the owner is added to the task board as a 'todo' (CEO routes it, verifier checks it). The agency never sends, calls or pays from here.
Commands: /status /tasks /blocked /jobs /help"""
import json, os, sys, time, fcntl, urllib.request, urllib.parse
OWNER = int(os.environ.get("TG_OWNER_CHAT", "0"))
TOKF = os.environ.get("TG_TOKEN_FILE", os.path.expanduser("~/.spx_telegram_token"))
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc"); OFFF = os.path.join(WEB, "telegram_offset.json")
def now(): return time.strftime("%Y-%m-%d %H:%M:%S")
def token(): return open(TOKF).read().strip()
def api(method, **kw):
    req = urllib.request.Request("https://api.telegram.org/bot%s/%s" % (token(), method), urllib.parse.urlencode(kw).encode())
    return json.load(urllib.request.urlopen(req, timeout=60))
_recent = []
def add_task(text):
    _recent[:] = [t for t in _recent if time.time() - t < 600]
    if len(_recent) >= 10: return None, "rate limit: 10 tasks per 10 minutes"
    import re as _re
    if _re.search(r'\d{6,}:[A-Za-z0-9_-]{30,}|(?i:password|passwd|api[_ -]?key|secret|token|otp|cvv)\s*[:=]|sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z_-]{20,}', text): return None, "this looks like a secret. NOT added. Never send keys or passwords in chat: use a vault link. If you pasted a real token, revoke it in BotFather."
    if len(text.strip()) < 8: return None, "too short (8+ characters)"
    _recent.append(time.time())
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); p = os.path.join(WEB, "tasks.json"); t = json.load(open(p)); nid = max(k["id"] for k in t["tasks"]) + 1
        t["tasks"].append({"id": nid, "title": text.strip()[:300], "status": "todo", "created": now(), "source": "telegram-owner", "from": "Owner (Telegram, locked chat)"}); json.dump(t, open(p, "w"), indent=1)
    return nid, None
def counts():
    ks = json.load(open(os.path.join(WEB, "tasks.json")))["tasks"]; c = {}
    for k in ks: c[k["status"]] = c.get(k["status"], 0) + 1
    return ks, c
def reply_for(text):
    t = text.strip()
    if t in ("/start", "/help"): return "SPX Agency. Send any task as plain text (8+ chars) and it goes to the task board. /status /tasks /blocked /jobs. The agency never sends messages, calls or payments from here."
    if t == "/status":
        ks, c = counts()
        try: d = json.load(open(os.path.join(WEB, "dashdata.json"))); sv = d.get("services") or {}; up = sum(1 for v in (sv.values() if isinstance(sv, dict) else [x.get("ok") for x in sv]) if v); n = len(sv)
        except Exception: up = n = 0
        return "Servers %d of %d up. Tasks %d: %s." % (up, n, len(ks), ", ".join("%d %s" % (v, k) for k, v in sorted(c.items())))
    if t == "/tasks":
        ks, _ = counts(); r = [k for k in ks if k["status"] in ("doing", "todo")][-8:]
        return "Open tasks:\n" + ("\n".join("#%d [%s] %s" % (k["id"], k["status"], k["title"][:80]) for k in r) or "none")
    if t == "/blocked":
        ks, _ = counts(); r = [k for k in ks if k["status"] == "blocked"][-6:]
        return "Blocked (%d total), latest:\n" % sum(1 for k in ks if k["status"] == "blocked") + "\n".join("#%d %s | %s" % (k["id"], k["title"][:50], (k.get("note") or "")[:60]) for k in r)
    if t == "/jobs":
        try: L = json.load(open(os.path.join(WEB, "bootcamp", "jobs.json"))); return "Practice jobs: %d queued of %d planned. %s" % (L["queued"], L["total_planned"], L.get("counts"))
        except Exception: return "no jobs ledger"
    if t.startswith("/"): return "unknown command. /help"
    nid, err = add_task(t)
    return ("Added as task #%d. CEO will route it, verifier will check it. Output is unverified model output." % nid) if nid else "Not added: " + err
def handle(u, send):
    m = u.get("message") or {}
    if not m: return
    if (m.get("chat") or {}).get("id") != OWNER or (m.get("from") or {}).get("id") != OWNER:
        print("ignored message from chat id", (m.get("chat") or {}).get("id"), flush=True); return  # locked: ignore everyone else silently
    if not m.get("text"): send(OWNER, "text only please"); return
    send(OWNER, reply_for(m["text"]))
def run():
    off = 0
    try: off = json.load(open(OFFF))["o"]
    except Exception: pass
    send = lambda cid, tx: api("sendMessage", chat_id=cid, text=tx[:3500])
    while True:
        try:
            r = api("getUpdates", offset=off, timeout=40, allowed_updates=json.dumps(["message"]))
            for u in r.get("result", []):
                off = u["update_id"] + 1
                try: handle(u, send)
                except Exception as e: print("handle error", type(e).__name__, flush=True)
                json.dump({"o": off}, open(OFFF, "w"))
        except Exception as e:
            print("poll error", type(e).__name__, flush=True); time.sleep(8)
if __name__ == "__main__":
    if not os.path.exists(TOKF): print("no token file yet: waiting for vault"); 
    while not os.path.exists(TOKF): time.sleep(30)
    run()
