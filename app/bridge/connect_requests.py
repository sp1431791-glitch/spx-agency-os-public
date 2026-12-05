"""Connection requests: owner pastes a link (website / app / API), it becomes a request + approval card. NOTHING is used until the owner approves.
After approval, a 'website' request is verified with one public, unauthenticated GET (https only, no private addresses, size-capped). Sign-in apps are never signed into here:
they go to 'waiting for vault link' and the assistant mints a vault link; passwords/tokens are never typed or stored on this page or in chat.
Files: $AGENCY_WEB/connection_requests.json + approvals.json cards (type connector_use). No send/spend code."""
import json, os, re, time, fcntl, socket, ipaddress, urllib.request, urllib.parse
import approvals
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc"); RF = os.path.join(WEB, "connection_requests.json")
KNOWN = {"github.com": ("GitHub", "api"), "drive.google.com": ("Google Drive", "login"), "docs.google.com": ("Google Docs", "login"), "notion.so": ("Notion", "login"), "notion.site": ("Notion", "login"), "slack.com": ("Slack", "login"),
         "instagram.com": ("Instagram", "login"), "facebook.com": ("Facebook", "login"), "linkedin.com": ("LinkedIn", "login"), "youtube.com": ("YouTube", "login"), "canva.com": ("Canva", "login"), "airtable.com": ("Airtable", "login"),
         "shopify.com": ("Shopify", "login"), "myshopify.com": ("Shopify", "login"), "wix.com": ("Wix", "login"), "wordpress.com": ("WordPress", "login"), "hf.co": ("Hugging Face", "login"), "huggingface.co": ("Hugging Face", "login"),
         "telegram.org": ("Telegram", "login"), "whatsapp.com": ("WhatsApp", "login")}
def _load():
    try: return json.load(open(RF))
    except Exception: return {"requests": []}
def _save(d): json.dump(d, open(RF + ".tmp", "w"), indent=1, ensure_ascii=False); os.replace(RF + ".tmp", RF)
def _safe_public(host):
    try:
        for fam, _, _, _, sa in socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP):
            ip = ipaddress.ip_address(sa[0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast: return False
        return True
    except Exception: return False
def classify(url):
    u = urllib.parse.urlparse(url); h = (u.hostname or "").lower()
    for dom, (nm, kind) in KNOWN.items():
        if h == dom or h.endswith("." + dom): return nm, kind
    return h, "website"
def add(url, name=None, purpose="read the public page to check it is reachable"):
    url = (url or "").strip()
    if re.search(r"(?i)(password|passwd|token|api[_-]?key|secret|sk-[A-Za-z0-9]{12,})", url): return None, "That link or text looks like it contains a secret. Not saved. Use a vault link for credentials."
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or not u.hostname or u.username or u.password: return None, "Only plain https links are accepted (no http, no user:pass@ in the link)."
    if not _safe_public(u.hostname): return None, "That address is not a public internet site (private or unreachable), so it is refused."
    nm, kind = classify(url)
    with open(os.path.join(WEB, ".conn.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); d = _load()
        if any(r["url"] == url and r["status"] in ("awaiting_owner_approval", "approved", "CONNECTED", "waiting_for_vault") for r in d["requests"]): return None, "Already requested."
        if len([r for r in d["requests"] if r["status"] == "awaiting_owner_approval"]) >= 10: return None, "10 requests already wait for approval. Decide those first."
        rid = "C-%04d" % (len(d["requests"]) + 1)
        r = {"id": rid, "url": url, "name": (name or nm)[:60], "kind": kind, "purpose": purpose[:120], "scope": ("read_public_page" if kind == "website" else "vault_login_owner_saves_it"), "expires_days": 30, "status": "awaiting_owner_approval", "created": time.strftime("%Y-%m-%d %H:%M:%S"), "card": None, "checked": None, "result": None}
        r["card"] = _card(r); d["requests"].append(r); _save(d)
    return r, None
def _card(r):
    p = os.path.join(WEB, "approvals.json")
    with open(os.path.join(WEB, ".approvals.lock"), "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        d = json.load(open(p)) if os.path.exists(p) else {"approvals": []}
        aid = "A-%04d" % (len(d["approvals"]) + 1)
        scope = "Read-only check of a public page: one GET request, no sign-in, no cookies." if r["kind"] == "website" else "No sign-in happens now. If approved, the assistant asks you for a vault link so you save the login yourself; nothing is typed in chat."
        a = {"id": aid, "type": "connector_use", "kind": "Connection request", "title": "Connect " + r["name"][:30], "role": "connections", "to_phone": "n/a", "risk": "Allows the agency to use this connection. Scope: " + scope, "reason": "You asked to connect %s (%s). Purpose: %s" % (r["name"], r["url"], r["purpose"]), "text": "Connect %s\n%s\nType: %s\nScope: %s" % (r["name"], r["url"], r["kind"], scope), "attachment": None, "status": "awaiting_owner_approval", "created": time.strftime("%Y-%m-%d %H:%M:%S"), "note": "Approve = allow this one connection use. Nothing else changes."}
        a["hash"] = approvals.chash(a); d["approvals"].append(a); json.dump(d, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)
    approvals.audit({"action": "card_created", "card": aid, "kind": "connector_use", "request": r["id"]}); return aid
def _verify_public(url):
    req = urllib.request.Request(url, headers={"User-Agent": "SPX-agency-connection-check/1.0"})
    class NoRedirectToPrivate(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            p = urllib.parse.urlparse(newurl)
            if p.scheme != "https" or not _safe_public(p.hostname or ""): raise urllib.error.HTTPError(newurl, code, "redirect to a non-public address refused", headers, fp)
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    op = urllib.request.build_opener(NoRedirectToPrivate)
    with op.open(req, timeout=10) as r:
        body = r.read(200000).decode("utf-8", "ignore"); m = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
        return {"http": r.status, "title": (m.group(1).strip()[:120] if m else ""), "final_url": r.geturl()}
def sync():
    """Apply owner decisions from approvals.json to requests. Called by the bot every minute. Returns list of change messages."""
    msgs = []
    try: A = json.load(open(os.path.join(WEB, "approvals.json")))["approvals"]
    except Exception: return msgs
    st = {a["id"]: a["status"] for a in A}
    with open(os.path.join(WEB, ".conn.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); d = _load(); ch = False
        for r in d["requests"]:
            s = st.get(r.get("card"))
            if r["status"] == "awaiting_owner_approval" and s:
                if s == "rejected_by_owner": r["status"] = "rejected"; ch = True; msgs.append("Connection %s rejected." % r["name"])
                elif s == "void_content_changed": r["status"] = "void"; ch = True
                elif s == "approved_by_owner_not_sent":
                    r["status"] = "approved"; ch = True
            if r["status"] == "approved":
                ch = True
                if r["kind"] == "website":
                    try: res = _verify_public(r["url"]); r.update(status="CONNECTED", checked=time.strftime("%Y-%m-%d %H:%M:%S"), result=res); msgs.append("Connected (read-only check ok): %s, HTTP %s" % (r["name"], res["http"]))
                    except Exception as e: r.update(status="ERROR", checked=time.strftime("%Y-%m-%d %H:%M:%S"), result={"error": str(e)[:100]}); msgs.append("Connection check failed for %s: %s" % (r["name"], str(e)[:80]))
                else: r["status"] = "waiting_for_vault"; msgs.append("Approved: %s. To finish, ask your assistant for a vault link so you can save the login safely." % r["name"])
        if ch: _save(d)
    return msgs
if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["add"]: print(add(*sys.argv[2:4]))
    elif sys.argv[1:2] == ["sync"]: print(sync())

def revoke(rid):
    """Owner revokes a connection at any time: status becomes revoked; pending approval card is voided. No secret is stored here, so there is nothing to wipe; vault logins are removed by the owner in the vault."""
    with open(os.path.join(WEB, ".conn.lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); d = _load()
        for r in d["requests"]:
            if r["id"] == rid and r["status"] != "revoked":
                old = r["status"]; r["status"] = "revoked"; r["revoked"] = time.strftime("%Y-%m-%d %H:%M:%S"); _save(d)
                try: approvals.audit({"action": "connector_revoked", "request": rid, "was": old})
                except Exception: pass
                return True, "Revoked %s." % r["name"] + (" If you saved a login in the vault for it, also delete that vault entry." if r["kind"] != "website" else "")
    return False, "No active connection with that id."
def is_usable(rid):
    """The ONLY check other code may use before touching a connection: CONNECTED, not revoked, not older than 30 days. Every actual use still needs its own approval card."""
    d = _load()
    for r in d["requests"]:
        if r["id"] == rid and r["status"] == "CONNECTED" and r.get("checked"):
            return (time.time() - time.mktime(time.strptime(r["checked"], "%Y-%m-%d %H:%M:%S"))) < r.get("expires_days", 30) * 86400
    return False
