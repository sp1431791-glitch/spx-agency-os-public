#!/usr/bin/env python3
"""Bootcamp real-work track. Queues practice jobs into the real task board (worker + verifier do them),
keeps a ledger /tmp/sc/bootcamp/jobs.json with real status, output file, verifier verdict and a local render test for html.
No sending, no spending, no APIs, no real people. Output is UNVERIFIED model output, verdicts are internal checks."""
import json, os, time, fcntl, subprocess, re, sys
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc"); CAP = int(os.environ.get("RW_CAP", "3"))
S = "Practice job in a sandbox with fictional data only. "
JOBS = [
 ("app-coder","APP: one self-contained html file, a mobile 390px habit tracker screen (add habit, tick today, streak count in localStorage). Working JS, no libraries."),
 ("web-coder","APP: one self-contained html file, a small expense splitter for 4 friends (fictional names), add expense, shows who owes whom. Working JS."),
 ("designer","APP: one self-contained html file, a dark navy and cyan login screen design for a mobile app (design only, no real auth), 390px wide."),
 ("app-coder","APP: one self-contained html file, a pomodoro timer with start, pause, reset and session counter. Working JS."),
 ("web-coder","APP: one self-contained html file, a landing page for a fictional tea shop with menu, hours and a contact form that does NOT send anything (shows a local thank-you)."),
 ("build-lead","APP: write a test plan with 10 concrete test cases for a mobile todo app screen, then list 3 likely bugs and how to check each."),
 ("bug-hunter","APP: review this buggy JS idea and find the bugs: a counter button whose handler is attached inside a loop with var i, and an async fetch result used before it resolves. Show corrected code."),
 ("app-coder","APP: one self-contained html file, a unit converter (length, weight, temperature) with working JS and 3 built-in self-test lines shown on the page."),
 ("researcher-lead","LIFE: plan a 3 day budget trip from India to Varanasi for a student. Use only general knowledge, mark every price as UNVERIFIED estimate, give a day by day plan and a packing list."),
 ("market-analyst","LIFE: compare 3 free note taking approaches for a student (paper, a markdown app, a spreadsheet) with pros, cons and a recommendation. Mark claims unverified."),
 ("reporter","LIFE: make a weekly study plan table for a class 12 student with 5 subjects, 2 hours per weekday and 4 on weekends, with revision slots. No medical or exam guarantee claims."),
 ("content-helper","LIFE: draft a polite WhatsApp message to a college friend asking to borrow notes for a missed class. DRAFT for the owner to review, not sent."),
 ("proposal-writer","LIFE: draft a one page proposal for a fictional local bakery wanting a simple website (scope, 3 deliverables, timeline, price shown as PLACEHOLDER). DRAFT for review, not sent."),
 ("outreach-drafter","LIFE: draft a first email to a fictional business asking for a 15 minute call about a website. DRAFT only, not sent, placeholders for name and address."),
 ("reminder-agent","LIFE: build a reminder schedule for a fictional month: 4 bill due dates, 2 exams, 1 birthday. Output a markdown table with dates and when to remind. Fictional data."),
 ("finance-watch","LIFE: create a simple monthly budget template in markdown for a student with Rs 8000 pocket money, categories and a savings rule. Fictional numbers, no advice claims."),
 ("support-agent","LIFE: write replies (as drafts) to 3 fictional customer complaints: late delivery, wrong item, refund question. Polite, honest, no promises of refunds."),
 ("knowledge-keeper","LIFE: write a short FAQ of 8 questions for a fictional tutoring service, plain language."),
 ("qa-lead","APP: write a 12 point release checklist for a small web app (login, 390px layout, errors, speed, privacy, backups)."),
 ("deploy-helper","APP: write a step by step runbook to host a static site on a free static host and roll back safely. Do not run anything."),
 ("ads-planner","LIFE: plan 2 weeks of organic (no ad spend) social posts for a fictional local gym, a table of day, idea, caption draft. Drafts only."),
 ("human-behaviour-researcher","LIFE: summarise 5 general principles for making a mobile app screen easy to use, with a short example each. Mark as unverified general knowledge."),
 ("video-director","LIFE: write a 60 second script and shot list for a fictional product demo video of a habit tracker app."),
 ("onboarding-agent","LIFE: write a 5 step onboarding checklist for a new fictional client of a small web agency, with what we ask them and what we deliver."),
]
def lock(fn):
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX); return fn()
def now(): return time.strftime("%Y-%m-%d %H:%M:%S")
LED = os.path.join(WEB, "bootcamp", "jobs.json")
def led(): 
    try: return json.load(open(LED))
    except Exception: return {"label": "Bootcamp real-work track. Real task board status, UNVERIFIED model output, verdicts are internal checks.", "jobs": []}
def render_test(path):
    try:
        r = subprocess.run(["timeout", "40", "google-chrome", "--headless", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=3000", "--dump-dom", "file://" + path], capture_output=True, text=True, timeout=50)
        dom = r.stdout; txt = re.sub(r"<[^>]+>", " ", dom)
        return "renders: %d chars DOM, %d words visible text" % (len(dom), len(txt.split())) if len(dom) > 200 else "render FAILED: DOM too small"
    except Exception as e: return "render test error: %s" % str(e)[:80]
def step():
    def f():
        t = json.load(open(os.path.join(WEB, "tasks.json"))); ks = t["tasks"]; L = led(); js = L["jobs"]
        mine = {j["task"] for j in js}
        openn = [k for k in ks if k.get("dispatched_by") == "bootcamp-real" and k["status"] in ("doing", "todo")]
        queued = 0
        for role, title in JOBS:
            if len(openn) + queued >= CAP: break
            if any(j["title"] == title for j in js): continue
            tid = max(k["id"] for k in ks) + 1
            ks.append({"id": tid, "title": "REALWORK: " + S + title, "role": role, "status": "doing", "dispatched_by": "bootcamp-real", "verifier": "qa-lead", "created": now()})
            js.append({"task": tid, "role": role, "title": title, "queued": now()}); queued += 1
        if queued: json.dump(t, open(os.path.join(WEB, "tasks.json"), "w"), indent=1)
        byid = {k["id"]: k for k in ks}
        for j in js:
            k = byid.get(j["task"]); 
            if not k: continue
            j["status"] = k["status"]; j["output"] = k.get("output"); j["audit"] = k.get("audit"); j["note"] = k.get("note"); j["finished"] = k.get("finished")
            if k.get("html") and "render" not in j:
                j["render"] = render_test(os.path.join(WEB, k["html"]))
        L["generated"] = now(); L["total_planned"] = len(JOBS); L["queued"] = len(js)
        L["counts"] = {s: sum(1 for j in js if j.get("status") == s) for s in {j.get("status") for j in js}}
        os.makedirs(os.path.dirname(LED), exist_ok=True); json.dump(L, open(LED, "w"), indent=1)
    lock(f)
if __name__ == "__main__":
    while True:
        try:
            if not os.path.exists(os.path.join(WEB, "control", "PAUSE_BOOTCAMP")): step()
        except Exception as e: print("rw error", e, flush=True)
        if os.environ.get("RW_ONCE"): break
        time.sleep(60)
