"""Approval cards (own design). State: awaiting_owner_approval -> approved_by_owner_not_sent | rejected_by_owner | changes_requested | void_content_changed.
Approval is bound to a content hash (recipient + text + attachment bytes). If the content changed after the card was made, the approval is void.
Every decision is appended to audit.jsonl. There is NO sending code here: approved means the owner accepted the wording, sending is a manual step."""
import json, os, time, hashlib, fcntl
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc")
def chash(a):
    h = hashlib.sha256((a.get("to_phone", "") + "|" + a.get("text", "") + "|").encode())
    p = os.path.join(WEB, a.get("attachment") or "")
    if a.get("attachment") and os.path.isfile(p): h.update(open(p, "rb").read())
    return h.hexdigest()[:16]
def audit(ev):
    ev["ts"] = time.strftime("%Y-%m-%d %H:%M:%S"); open(os.path.join(WEB, "audit.jsonl"), "a").write(json.dumps(ev) + "\n")
def decide(aid, decision, shown_hash, who="owner"):
    pth = os.path.join(WEB, "approvals.json")
    with open(os.path.join(WEB, ".approvals.lock"), "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX); d = json.load(open(pth)); a = next((x for x in d["approvals"] if x["id"] == aid), None)
        if not a: return {"ok": False, "error": "no such card"}
        if a["status"] != "awaiting_owner_approval": return {"ok": False, "error": "already " + a["status"]}
        if decision not in ("approve", "reject", "changes"): return {"ok": False, "error": "bad decision"}
        cur = chash(a); res = "void_content_changed" if (decision == "approve" and shown_hash != cur) else {"approve": "approved_by_owner_not_sent", "reject": "rejected_by_owner", "changes": "changes_requested"}[decision]
        a["status"] = res; a["decided"] = time.strftime("%Y-%m-%d %H:%M:%S"); a["decided_hash"] = shown_hash; json.dump(d, open(pth + ".tmp", "w"), indent=1); os.replace(pth + ".tmp", pth)
    audit({"action": "approval_" + decision, "card": aid, "result": res, "by": who, "hash": shown_hash}); return {"ok": res != "void_content_changed", "status": res}
