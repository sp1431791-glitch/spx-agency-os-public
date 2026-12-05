"""Outbound AI-call manager, DRY-RUN ONLY.
There is NO telephony code in this package. Dialer = SimDialer (random outcomes, no network, no sockets). RealDialer raises on purpose.
Parts: lead import -> compliance gate -> owner approval gate -> queue + concurrency -> script state machine -> call log (sqlite) -> outcomes -> retry rules.
Run:  python3 callmgr.py demo            (synthetic 103 TEST leads, 100 at once, prints a report)
      python3 callmgr.py import leads.csv  (columns: name,phone,area,source,consent_basis,ndnc_status,ndnc_checked)
      python3 callmgr.py card              (creates the owner approval card: script hash + list hash)
"""
import asyncio, csv, hashlib, json, os, random, re, sqlite3, sys, time, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); DB = os.path.join(HERE, "calls.db"); KILL = os.path.join(HERE, "KILL")
SCRIPT = os.path.join(HERE, "..", "sales", "cold-call-skeleton.md")
POLICY = {"max_concurrency": 100, "window_start": 10, "window_end": 19,   # stricter than TRAI's 9-21 on purpose
          "max_attempts": 3, "retry_gap_min": {"no_answer": 180, "busy": 120}, "cooldown_days_after_no": 30,
          "ndnc_max_age_days": 30,        # NDNC scrub result must be this fresh
          "require_line": "140_registered", "ai_disclosure": True}
SCHEMA = """create table if not exists leads(id integer primary key, name text, phone text unique, area text, source text, consent_basis text, ndnc_status text, ndnc_checked text, internal_dnc int default 0, status text default 'new', attempts int default 0, next_try text, last_outcome text, note text);
create table if not exists calls(id integer primary key, lead_id int, started text, ended text, mode text, line text, outcome text, state_path text, seconds real);
create table if not exists recordings(id integer primary key, call_id int, disclosure_played int, audio_path text, transcript text, summary text, keep_until text, deleted int default 0);
create table if not exists events(id integer primary key, ts text, kind text, detail text);"""
def db():
    c = sqlite3.connect(DB, timeout=10); c.row_factory = sqlite3.Row; c.executescript(SCHEMA); return c
def log(c, kind, detail): c.execute("insert into events(ts,kind,detail) values(?,?,?)", (dt.datetime.now().isoformat(timespec="seconds"), kind, str(detail)[:300]))
# ---------- lead import ----------
def norm_phone(p):
    d = re.sub(r"\D", "", p or "")
    if len(d) == 12 and d.startswith("91"): d = d[2:]
    if len(d) == 11 and d.startswith("0"): d = d[1:]
    return "+91" + d if re.fullmatch(r"[6-9]\d{9}", d) else None
def import_csv(path):
    c = db(); ok = bad = dup = 0
    for r in csv.DictReader(open(path, encoding="utf-8")):
        p = norm_phone(r.get("phone"))
        if not p: bad += 1; continue
        try: c.execute("insert into leads(name,phone,area,source,consent_basis,ndnc_status,ndnc_checked) values(?,?,?,?,?,?,?)", (r.get("name", "")[:80], p, r.get("area", ""), r.get("source", ""), r.get("consent_basis", ""), r.get("ndnc_status", "unknown"), r.get("ndnc_checked", ""))); ok += 1
        except sqlite3.IntegrityError: dup += 1
    c.commit(); log(c, "import", f"ok={ok} bad={bad} dup={dup}"); c.commit(); return ok, bad, dup
# ---------- compliance gate (every attempt, every lead) ----------
def gate(l, now, real=False, line="sim"):
    """Returns list of blocking reasons. Empty list = allowed."""
    why = []
    if os.path.exists(KILL): why.append("kill switch on")
    if l["internal_dnc"]: why.append("on our own do-not-call list")
    if l["status"] in ("done_no", "done_meeting", "blocked"): why.append("lead closed: " + l["status"])
    if l["attempts"] >= POLICY["max_attempts"]: why.append("max attempts reached")
    if not (POLICY["window_start"] <= now.hour < POLICY["window_end"]): why.append("outside calling window %02d-%02d IST" % (POLICY["window_start"], POLICY["window_end"]))
    if l["next_try"] and l["next_try"] > now.isoformat(timespec="seconds"): why.append("retry not due until " + l["next_try"])
    if l["ndnc_status"] != "clear": why.append("NDNC status is '%s' (must be 'clear' from a real scrub)" % l["ndnc_status"])
    else:
        try:
            age = (now.date() - dt.date.fromisoformat(l["ndnc_checked"])).days
            if age > POLICY["ndnc_max_age_days"]: why.append("NDNC scrub is %d days old" % age)
        except Exception: why.append("NDNC scrub date missing")
    if not l["consent_basis"]: why.append("no recorded basis (consent / public business listing + purpose)")
    if real and line != POLICY["require_line"]: why.append("real calls need a 140-series line via a registered telemarketer, got '%s'" % line)
    return why
# ---------- script state machine (from sales/cold-call-skeleton.md) ----------
OPENER = "Namaste sir, main Owner ki agency ka AI assistant bol raha hoon, India se. Ye call quality aur follow-up ke liye record hoti hai; aapko aitraaz ho to bol dijiye, main abhi band kar dunga. Hum gyms ke saath kaam karte hain, aur main bas jaanna chahta tha ki aap members ki enquiries kaise sambhalte hain. Do minute hain aapke paas?"
# Rapport-first flow (owner order 2026-12-02). Answers: yes / objection / busy / no / stop (stop = they object to recording or say do-not-call)
FLOW = {"OPENER": {"yes": "RAPPORT", "busy": "CALLBACK", "no": "END_NO", "stop": "END_DNC"},
        "RAPPORT": {"yes": "DISCOVER", "no": "END_NO", "stop": "END_DNC"},
        "DISCOVER": {"yes": "PAIN", "no": "END_NO", "busy": "CALLBACK", "stop": "END_DNC"},
        "PAIN": {"yes": "PIVOT", "no": "END_NO", "busy": "CALLBACK", "stop": "END_DNC"},
        "PIVOT": {"yes": "ASK", "objection": "OBJECTION", "no": "END_NO", "stop": "END_DNC"},
        "OBJECTION": {"yes": "ASK", "no": "END_NO", "busy": "CALLBACK", "stop": "END_DNC"},
        "ASK": {"yes": "CLOSE", "objection": "OBJECTION", "no": "END_NO", "busy": "CALLBACK", "stop": "END_DNC"}}
TERMINAL = {"CLOSE": "meeting", "END_NO": "no", "CALLBACK": "callback", "END_DNC": "do_not_call"}
LINES = {"OPENER": "AI: " + OPENER[:70] + "...", "RAPPORT": "AI: kitne saal se chal raha hai gym? ...waah, badhiya.", "DISCOVER": "AI: naye enquiry ka jawab kaun deta hai? ...raat ko kya hota hai?",
         "PAIN": "AI: matlab kabhi jawab late jata hai, sahi samjha? mahine mein kitne log nikal jaate honge?", "PIVOT": "AI: aapne jo bataya usi par hum kaam karte hain... kya main 2 line mein bata doon?",
         "OBJECTION": "AI: (ek sawal, phir wapas 15 minute)", "ASK": "AI: kya hum 15 minute mil sakte hain? kal 11 ya parso 4?", "CLOSE": "AI: theek hai, confirm karta hoon. dhanyavaad.", "END_NO": "AI: samajh gaya, dhanyavaad.", "END_DNC": "AI: theek hai, dobara call nahi karenge. Recording hata di jayegi.", "CALLBACK": "AI: koi baat nahi, kab call karun?"}
def run_script(answer_fn, max_objections=1):
    st, path, obj = "OPENER", ["OPENER"], 0
    while st not in TERMINAL:
        a = answer_fn(st)
        if a == "objection":
            obj += 1
            if obj > max_objections: a = "no"          # one objection = one question, then offer once / end politely
        st = FLOW[st].get(a, "END_NO"); path.append(st)
    return TERMINAL[st], path
def transcript(path, r):
    out = []
    for st in path:
        if st in LINES: out.append(LINES[st]); out.append("CUSTOMER: " + r.choice(["haan boliye", "hmm", "achha", "thoda busy hoon", "dekhte hain", "theek hai"]))
    return "\n".join(out)
# ---------- dialers ----------
class SimDialer:
    mode = "SIMULATION"; line = "sim"
    def __init__(self, scale=0.01, seed=7): self.r = random.Random(seed); self.scale = scale
    async def call(self, lead):
        x = self.r.random()
        if x < .35: await asyncio.sleep(self.r.uniform(15, 30) * self.scale); return "no_answer", ["RING"], 25
        if x < .42: await asyncio.sleep(3 * self.scale); return "busy", ["RING"], 3
        def ans(state):
            y = self.r.random()
            if y < .02: return "stop"
            if state in ("RAPPORT", "DISCOVER", "PAIN"): return "yes" if y < .80 else "busy" if y < .88 else "no"
            return "yes" if y < .45 else "objection" if y < .70 else "busy" if y < .78 else "no"
        secs = self.r.uniform(20, 90); await asyncio.sleep(secs * self.scale); o, p = run_script(ans); return o, p, secs
class RealDialer:
    mode = "REAL"
    def __init__(self, *a, **k): raise RuntimeError("RealDialer is intentionally not implemented. Needs: owner-approved script+list, paid 140-series line via registered telemarketer, STT+TTS keys. See README_hi.md.")
# ---------- manager ----------
def next_retry(outcome, now):
    m = POLICY["retry_gap_min"].get(outcome)
    return (now + dt.timedelta(minutes=m)).isoformat(timespec="seconds") if m else None
async def run_campaign(dialer, now, limit=None, concurrency=None):
    c = db(); concurrency = concurrency or POLICY["max_concurrency"]
    leads = [dict(r) for r in c.execute("select * from leads where status in ('new','retry') order by id")]
    allowed, blocked = [], {}
    for l in leads:
        w = gate(l, now, real=(dialer.mode == "REAL"), line=dialer.line)
        if w:
            for x in w: blocked[x] = blocked.get(x, 0) + 1
            continue
        allowed.append(l)
    if limit: allowed = allowed[:limit]
    sem = asyncio.Semaphore(concurrency); live = peak = 0; res = {}
    async def one(l):
        nonlocal live, peak
        async with sem:
            if os.path.exists(KILL): return
            live += 1; peak = max(peak, live); t0 = dt.datetime.now()
            try: out, path, secs = await dialer.call(l)
            finally: live -= 1
            c2 = db()
            c2.execute("insert into calls(lead_id,started,ended,mode,line,outcome,state_path,seconds) values(?,?,?,?,?,?,?,?)", (l["id"], t0.isoformat(timespec="seconds"), dt.datetime.now().isoformat(timespec="seconds"), dialer.mode, dialer.line, out, ">".join(path), secs))
            call_id = c2.execute("select max(id) from calls").fetchone()[0]
            if out not in ("no_answer", "busy"):   # a recording exists only if someone picked up and the disclosure line (OPENER) was played
                if out == "do_not_call": c2.execute("insert into recordings(call_id,disclosure_played,audio_path,transcript,summary,deleted) values(?,?,?,?,?,1)", (call_id, 1, None, None, "deleted: customer objected / do-not-call", ))
                else:
                    keep = None if out == "meeting" else (now + dt.timedelta(days=90)).date().isoformat()
                    c2.execute("insert into recordings(call_id,disclosure_played,audio_path,transcript,summary,keep_until) values(?,?,?,?,?,?)", (call_id, 1, "(none in simulation: real audio needs a telephony line)", transcript(path, random.Random(call_id)), "outcome=%s path=%s" % (out, ">".join(path)), keep))
            at = l["attempts"] + 1
            if out == "do_not_call": st, nt = "blocked", None; c2.execute("update leads set internal_dnc=1 where id=?", (l["id"],))
            elif out == "meeting": st, nt = "done_meeting", None
            elif out == "no": st, nt = "done_no", (now + dt.timedelta(days=POLICY["cooldown_days_after_no"])).isoformat(timespec="seconds")
            elif out == "callback": st, nt = "retry", next_retry("busy", now)
            else: st, nt = ("retry", next_retry(out, now)) if at < POLICY["max_attempts"] else ("done_unreached", None)
            c2.execute("update leads set attempts=?,status=?,next_try=?,last_outcome=? where id=?", (at, st, nt, out, l["id"])); c2.commit(); c2.close(); res[out] = res.get(out, 0) + 1
    await asyncio.gather(*[one(l) for l in allowed])
    log(c, "campaign", f"{dialer.mode} allowed={len(allowed)} blocked={blocked} peak={peak} results={res}"); c.commit()
    return {"mode": dialer.mode, "leads": len(leads), "allowed": len(allowed), "blocked_reasons": blocked, "peak_concurrent": peak, "results": res}
# ---------- approval gate ----------
def fingerprints():
    c = db(); lst = "\n".join(r[0] for r in c.execute("select phone from leads order by phone"))
    return hashlib.sha256(open(SCRIPT, "rb").read() + OPENER.encode()).hexdigest()[:16], hashlib.sha256(lst.encode()).hexdigest()[:16], c.execute("select count(*) from leads").fetchone()[0]
def make_card():
    sys.path.insert(0, os.path.join(HERE, "..", "bridge")); import approvals, fcntl
    WEB = approvals.WEB; sh, lh, n = fingerprints(); p = os.path.join(WEB, "approvals.json")
    with open(os.path.join(WEB, ".approvals.lock"), "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX); d = json.load(open(p)) if os.path.exists(p) else {"approvals": []}; aid = "A-%04d" % (len(d["approvals"]) + 1)
        a = {"id": aid, "type": "call_campaign", "kind": "Call campaign (needs paid line, not available yet)", "title": "AI call campaign: %d leads" % n, "role": "calls", "to_phone": "n/a", "risk": "Approving does NOT place calls today: no telephony exists. It records that this exact script + list are approved for a future compliant line.", "reason": "Script hash %s, list hash %s, %d leads." % (sh, lh, n), "text": OPENER + "\n\n(full script: sales/cold-call-skeleton.md)", "attachment": None, "status": "awaiting_owner_approval", "created": time.strftime("%Y-%m-%d %H:%M:%S"), "note": "Any change to script or list voids this approval."}
        a["hash"] = approvals.chash(a); d["approvals"].append(a); json.dump(d, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)
    return aid
def demo():
    if os.path.exists(DB): os.remove(DB)
    p = os.path.join(HERE, "demo_leads.csv"); r = random.Random(1); today = dt.date.today().isoformat()
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow("name,phone,area,source,consent_basis,ndnc_status,ndnc_checked".split(","))
        for i in range(103):
            ndnc = "clear" if i % 10 else ("registered_dnd" if i % 20 == 0 else "unknown")
            w.writerow([f"TEST GYM {i+1:03d}", f"98{r.randint(0,99999999):08d}"[:10] if i != 5 else "12345", "India", "synthetic", "public business listing, B2B intro" if i % 17 else "", ndnc, today if ndnc == "clear" else ""])
    print("import ok/bad/dup:", import_csv(p))
    noon = dt.datetime.now().replace(hour=12, minute=0, second=0)
    print(json.dumps(asyncio.run(run_campaign(SimDialer(), noon)), indent=1))
    print(json.dumps(asyncio.run(run_campaign(SimDialer(), noon.replace(hour=22))), indent=1))
    c = db(); print("recordings:", dict(c.execute("select deleted,count(*) from recordings group by 1").fetchall()), "(0=kept transcript, 1=deleted after objection)"); print("sample transcript:\n" + (c.execute("select transcript from recordings where transcript is not null limit 1").fetchone()[0]))
    print("outcomes in log:", dict(c.execute("select outcome,count(*) from calls group by 1").fetchall()))
    try: asyncio.run(run_campaign(RealDialer(), noon))
    except RuntimeError as e: print("RealDialer:", e)
if __name__ == "__main__":
    a = sys.argv[1:2]
    if a == ["demo"]: demo()
    elif a == ["import"]: print(import_csv(sys.argv[2]))
    elif a == ["card"]: print(make_card())
    else: print(__doc__)
