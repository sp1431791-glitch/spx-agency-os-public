#!/usr/bin/env python3
"""Feeds INTERNAL real-work tasks to the roster, max CAP open at a time (free providers rate-limit with 429).
Drafts only. No real people, no scraping, no sending. Output is UNVERIFIED model output until the owner approves.
Ledger: /tmp/sc/bootcamp/feed.json. Also requeues tasks blocked by provider failure (429/402) once each.
Phases P1-P10: the active phase comes from /tmp/sc/bootcamp/phase (default P1). Advance by writing P2, P3, ... there."""
import json, os, time, fcntl
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc"); CAP = int(os.environ.get("FEED_CAP", "2"))
P = "INTERNAL DRAFT for the owner to review, not sent, no real person named, mark facts UNVERIFIED. "
PHASES = {
"P1": [
 ("outreach-drafter","India gyms: write 3 short first-contact message drafts (WhatsApp style, Hinglish and English) offering a simple website and Instagram content help. Placeholders for owner name and gym name."),
 ("market-analyst","India gyms: list the 8 most common problems a small local gym has with online presence and what a small agency can offer for each. General knowledge, mark UNVERIFIED."),
 ("proposal-writer","India gyms: one page proposal template for a gym website plus 4 weeks of posts. Price shown as PLACEHOLDER."),
 ("content-helper","India gyms: 14 day organic Instagram content calendar for a generic local gym, day, idea, caption draft in simple Hinglish. No health or cure claims, no medical advice."),
 ("ads-planner","India gyms: plan a free lead path: how an owner can get enquiries without ad spend, steps and what to measure. UNVERIFIED."),
 ("knowledge-keeper","Agency docs: write a plain one page 'How the SPX Agency works' for a new client: what we do, what we never do (never send as you without approval), how approvals work."),
 ("onboarding-agent","Agency docs: client intake form with 12 questions for a small local business, plain language."),
 ("qa-lead","Agency docs: a pre-delivery checklist for any website we hand to a client (390px, links, forms, speed, privacy, backup)."),
 ("support-agent","Agency docs: 6 reply drafts for common client messages: delay, scope change, price question, revision request, payment reminder, thanks. Polite and honest."),
 ("reporter","Agency docs: a weekly client report template: done, in progress, next, blockers. Placeholders only."),
],
"P2": [
 ("outreach-drafter","Sales ethics: a gym owner replied asking kitne mein hoga. Write 2 reply drafts (Hinglish, English) giving an honest PLACEHOLDER price, one easy way to say no, and one clear next step. Apply roles/knowledge/sales-ethics.md."),
 ("call-agent","Sales ethics: write a 5 minute first-call script for a fictional gym owner: intro, 3 discovery questions, honest close. Note DND status as UNKNOWN and say calls only happen after the owner approves and confirms the number is not on DND."),
 ("whatsapp-agent","Sales ethics: draft an opt-in confirmation message and 2 short value-first follow-up messages for a fictional lead. Include a one-line opt-out. State that sending requires confirmed opt-in per WhatsApp policy."),
 ("follow-up-helper","Sales ethics: design a 4 touch follow-up rhythm over 14 days for a fictional lead who went quiet, with the exact stop rule after the last touch. No guilt trips, no fake deadlines."),
 ("sales-lead","Sales ethics: define a 3 stage pipeline (contacted, interested, proposal) for local gyms with entry and exit criteria per stage and what counts as a real signal vs a polite maybe."),
 ("proposal-writer","Sales ethics: here is a pushy paragraph: 'Only 2 slots left, prices double Monday, 500+ happy clients, guaranteed results.' Rewrite it into an honest version with the same offer, and list which claims were removed and why."),
 ("outreach-drafter","Sales ethics: draft a breakup message (last touch) for a fictional lead: polite, door open, no pressure, one line. Hinglish and English versions."),
 ("market-analyst","Sales ethics: list 6 honest answers to the most common objection 'bahut mehnga hai' for a small agency, each one respectful and none using pressure."),
],
"P3": [
 ("invoice-agent","Money docs: invoice template for a small agency: fields, tax line as PLACEHOLDER, payment terms in plain words, late fee policy stated honestly. Fictional data only."),
 ("billing-agent","Money docs: billing FAQ of 8 questions a small client asks (advance, refund, part payment, late fee, receipt). Plain Hinglish-friendly answers, no legal claims."),
 ("payment-matcher","Money docs: write a reconciliation procedure: match 5 fictional payments (with dates and amounts) to 4 fictional invoices, find the mismatch, show the steps."),
 ("finance-watch","Money docs: monthly expense tracker template for a small agency in markdown: categories, a simple rule for what to record daily, fictional numbers."),
 ("reminder-agent","Money docs: a 3 step payment reminder sequence (due today, 3 days late, 7 days late), polite and firm, no threats, no shame. Drafts only."),
 ("sales-lead","Money docs: pricing worksheet: 3 tiers (basic site, site plus content, monthly care) with what is honestly included in each, prices as PLACEHOLDER."),
 ("finance-watch","Money docs: one page 'where the money goes' explainer template an agency can send a client so the price feels fair. No fake breakdowns."),
 ("billing-agent","Money docs: refund policy draft for a small agency: what is refundable, what is not, timelines. Honest and simple, mark legal points UNVERIFIED."),
],
"P4": [
 ("support-agent","Support: 8 reply drafts for hard client messages: angry about delay, wants free extra work, compares us to a cheaper freelancer, unhappy with a draft, asks for refund, vague complaint, scope creep, silence after delivery. Polite, honest, no over-promising."),
 ("ticket-router","Support: write triage rules for incoming client messages: 4 priority levels with response-time targets and 3 example messages per level. Fictional examples."),
 ("onboarding-agent","Support: client welcome pack outline: what happens in week 1, what we need from them, how approvals work, how to reach us. Plain language."),
 ("ops-lead","Support: internal response-time targets doc: who answers what, escalation path, what we never promise. One page."),
 ("knowledge-keeper","Support: internal glossary of 15 agency terms in plain Hinglish-friendly words for new clients (hosting, domain, revision, scope, retainer)."),
 ("support-agent","Support: draft a 'we made a mistake' message: late by 2 days on a fictional deliverable. Own it, give the new date, no excuses. Draft only."),
 ("follow-up-helper","Support: after-delivery check-in rhythm: 3 touches (day 2, day 7, day 30) with the goal of each and exact stop rule. Drafts only."),
 ("ticket-router","Support: write a one page escalation policy: when a ticket goes to the owner, how it is presented, what the owner decides. No auto-sending."),
],
"P5": [
 ("market-analyst","Research: India tutoring centres: 8 common problems with student intake and parent communication, and what a small agency could offer for each. General knowledge, mark UNVERIFIED."),
 ("researcher-lead","Research: write a competitor review method: 6 things to note about any local competitor's public page, how to record them, what we never do (no scraping logged-in pages, no copying)."),
 ("human-behaviour-researcher","Research: 5 hypotheses for why small local business owners hesitate to pay for a website, each marked UNVERIFIED, each with one honest way an agency can address it."),
 ("knowledge-keeper","Research: a one page research summary template: question, what we know, what we do not know, sources, confidence."),
 ("growth-helper","Research: 3 growth experiments for a small agency (referral ask, before-after post, free audit), ranked by effort, each with an honest success measure."),
 ("market-analyst","Research: compare 4 ways a local business can take bookings (phone, WhatsApp, a form, a walk-in register), pros and cons for the owner, mark claims UNVERIFIED."),
 ("researcher-lead","Research: list 10 questions to answer before quoting any local business website, grouped by business, customer and content. No real business named."),
 ("human-behaviour-researcher","Research: 5 principles for writing messages busy shop owners actually read, with a short example each. Mark as unverified general knowledge."),
],
"P6": [
 ("content-helper","Content: 14 day organic content calendar for a fictional tuition centre: day, idea, caption draft in simple Hinglish. No exam guarantees, no rank claims."),
 ("ads-planner","Content: zero budget launch plan for a fictional bakery's first month online: what to post, where, what to measure. No ad spend, UNVERIFIED claims marked."),
 ("video-director","Content: script for a 30 second reel showing a fictional gym transformation of the SPACE (not bodies): shot list, text overlays, caption draft. No body or health claims."),
 ("designer","Content: brand one-pager for a fictional agency client (chai shop): 2 color palettes with hex codes, type pairing using system fonts, 5 tone-of-voice rules. No external assets."),
 ("growth-helper","Content: design an honest referral ask for a fictional happy client: what is offered (real, small), how it is worded, when to ask. Draft only."),
 ("content-helper","Content: write 5 Google Business Profile post drafts for a fictional salon: offers honest, no fake urgency, prices as PLACEHOLDER."),
 ("video-director","Content: shot-by-shot plan for a 15 second before/after reel of a fictional shop's new signboard. Draft only, no real footage needed."),
 ("ads-planner","Content: measurement sheet: for 2 weeks of organic posts, which 5 numbers to note daily and what each one tells you. Plain words."),
],
"P7": [
 ("app-coder","APP: one self-contained html file, a 390px fee tracker for a tutor: add student, mark month paid, total collected this month, localStorage. Working JS, no libraries."),
 ("web-coder","APP: one self-contained html file, a 390px landing page for a fictional coaching centre with batch timings, fees table and an enquiry form that does NOT send (local thank-you only)."),
 ("bug-hunter","APP: find and fix the bugs in this idea: a fee total computed by summing strings with +, and a list rendered with innerHTML from user input. Show corrected code and explain each fix in one line."),
 ("qa-lead","APP: apply the pre-delivery checklist to the fee tracker brief: write the 10 checks you would run on it and the pass condition for each."),
 ("deploy-helper","APP: runbook: host a single html file on a free static host, verify it at 390px in Chrome headless, and roll back. Write steps only, run nothing."),
 ("web-coder","APP: one self-contained html file, a 390px invoice preview (fictional data, TEST watermark) with print-friendly styling. Working JS."),
 ("app-coder","APP: one self-contained html file, a 390px attendance grid for 10 fictional students over 4 weeks, tap to toggle, saved in localStorage."),
 ("build-lead","APP: write the build order for a 3 page fictional client site (home, services, contact): what is built first, what is checked at each step, who verifies."),
],
"P8": [
 ("lead-capture","Chain, fictional client Spark Fitness India: from this fictional enquiry 'Sir website chahiye, budget kam hai, Instagram bhi sambhalna hai' write an intake summary: needs, budget signal, 5 follow-up questions. Fictional."),
 ("onboarding-agent","Chain, Spark Fitness: kickoff call agenda for 20 minutes: goals, content needed from them, timeline, how approvals work. Plain language."),
 ("proposal-writer","Chain, Spark Fitness: one page proposal: 3 page site plus 12 posts a month, timeline 2 weeks, price PLACEHOLDER, honest scope exclusions listed."),
 ("site-builder","Chain, Spark Fitness: site outline and draft copy for home, plans, contact: real-feeling structure, all facts PLACEHOLDER, no health or transformation claims."),
 ("designer","Chain, Spark Fitness: visual direction note: palette (2 options, hex), font pairing from system fonts, photo style guidance. No external assets."),
 ("qa-lead","Chain, Spark Fitness: run the pre-delivery checklist against the site outline: list every check as pass, fail or cannot-check-yet with one line why."),
 ("billing-agent","Chain, Spark Fitness: invoice draft for the proposal: 50 percent advance, 50 on delivery, PLACEHOLDER amounts, plain payment terms. Draft only."),
 ("reporter","Chain, Spark Fitness: week 1 client report using the fictional project: done (outline, direction), in progress (copy), next (build), blockers (photos needed from client). Placeholders."),
],
"P9": [
 ("ceo","Management: weekly agency memo from the real board: read dashdata.json counts and write a 5 line honest memo (done this week, stuck, one decision for the owner). Real counts only."),
 ("ops-lead","Management: capacity plan: with cap 2 feeds and cap 3 practice jobs, how many tasks a week the roster can honestly finish, and what to raise first if quality drops. Use real matrix.json numbers."),
 ("build-lead","Management: retrospective on the last 3 rejected tasks from the real board: what the verifier said, one process change each to prevent it. Real data only."),
 ("qa-lead","Management: draft verifier rubric v2: 8 pass/fail checks for any draft task (claims marked, no sending, format, honesty). One line each."),
 ("knowledge-keeper","Management: lessons-learned digest from the real feed.json ledger: 5 patterns across jobs (which roles pass first time, which stall). Real data only."),
 ("ops-lead","Management: write the agency's honest SLA one-pager: what we deliver in what time, what is never promised. No fake guarantees."),
 ("ceo","Management: draft the owner a one page 'state of the agency' summary template that pulls only real ledger counts, with a section for decisions needed."),
 ("ticket-router","Management: define 5 internal alert rules (what wakes the owner vs what waits): examples from real past events like provider 429 storms and PHONE_KILL."),
],
"P10": [
 ("lead-capture","Capstone, fictional Mittal Bakers India: intake summary from this fictional enquiry 'Cake orders WhatsApp pe aate hain, rate list bhejni hai, website simple chahiye'. Needs, 5 questions. Fictional."),
 ("sales-lead","Capstone, Mittal Bakers: 3 stage pipeline plan for this one client with next action per stage, honest about what we do not know."),
 ("proposal-writer","Capstone, Mittal Bakers: one page proposal: menu page, rate list, WhatsApp enquiry button (opens a chat, sends nothing automatically), price PLACEHOLDER."),
 ("content-helper","Capstone, Mittal Bakers: 7 day launch content plan: day, idea, caption draft, Hinglish. No health claims, no fake reviews."),
 ("site-builder","Capstone, Mittal Bakers: full draft copy for a one page site: header, menu table with PLACEHOLDER prices, order steps, honest delivery area line."),
 ("app-coder","Capstone, Mittal Bakers: one self-contained html file, 390px menu and rate list page with a tap-to-copy order format button. Working JS, fictional items."),
 ("qa-lead","Capstone, Mittal Bakers: pre-delivery checklist run against the menu page brief: every check pass, fail or cannot-check-yet, one line each."),
 ("billing-agent","Capstone, Mittal Bakers: invoice draft and payment terms, PLACEHOLDER amounts, plain words, draft only."),
 ("reporter","Capstone, Mittal Bakers: launch week report template filled with fictional TEST data, labelled TEST, showing what the owner would see."),
 ("knowledge-keeper","Capstone: close-out doc: what this fictional project taught, templates worth keeping, one honest paragraph on what a real version would need."),
],
}
def active_phase():
    try: return (open(os.path.join(WEB, "bootcamp", "phase")).read().strip() or "P1")
    except Exception: return "P1"
def now(): return time.strftime("%Y-%m-%d %H:%M:%S")
def step():
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        t = json.load(open(os.path.join(WEB, "tasks.json"))); ks = t["tasks"]
        fp = os.path.join(WEB, "bootcamp", "feed.json")
        try: L = json.load(open(fp))
        except Exception: L = {"label": "Backlog feed. Real task board status, UNVERIFIED model output.", "jobs": [], "requeued": []}
        mine = {j["task"] for j in L["jobs"]}
        openn = [k for k in ks if k.get("dispatched_by") == "backlog-feed" and k["status"] in ("doing", "todo")]
        room = CAP - len(openn)
        for k in ks:  # requeue provider-failure blocks once
            if room <= 0: break
            if k["status"] == "blocked" and "provider failure" in str(k.get("note", "")) and k["id"] not in L["requeued"]:
                k["status"] = "doing"; k["note"] = "requeued " + now() + " after provider failure"; L["requeued"].append(k["id"]); room -= 1
        ph = active_phase()
        for role, title in PHASES.get(ph, PHASES["P1"]):
            if room <= 0: break
            if any(j["title"] == title for j in L["jobs"]): continue
            tid = max(k["id"] for k in ks) + 1
            ks.append({"id": tid, "title": "FEED: " + P + title, "role": role, "status": "doing", "dispatched_by": "backlog-feed", "verifier": "qa-lead", "created": now()})
            L["jobs"].append({"task": tid, "role": role, "title": title, "phase": ph, "queued": now()}); room -= 1
        byid = {k["id"]: k for k in ks}
        for j in L["jobs"]:
            k = byid.get(j["task"])
            if k: j["status"] = k["status"]; j["output"] = k.get("output"); j["note"] = k.get("note"); j["finished"] = k.get("finished")
        L["generated"] = now(); L["phase"] = ph; L["planned"] = sum(len(v) for v in PHASES.values())
        L["counts"] = {s: sum(1 for j in L["jobs"] if j.get("status") == s) for s in {j.get("status") for j in L["jobs"]}}
        json.dump(t, open(os.path.join(WEB, "tasks.json"), "w"), indent=1); json.dump(L, open(fp, "w"), indent=1)
if __name__ == "__main__":
    while True:
        try:
            if not os.path.exists(os.path.join(WEB, "control", "PAUSE_BOOTCAMP")): step()
        except Exception as e: print("feed error", e, flush=True)
        if os.environ.get("FEED_ONCE"): break
        time.sleep(90)
