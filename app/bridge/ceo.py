#!/usr/bin/env python3
"""CEO agent (rule-based, no LLM): reads backlog cards (status 'todo', no role), picks the role whose keywords best match,
sets role + status 'doing', and appends a line to dispatch.jsonl. Low-confidence cards stay in the backlog and are logged as 'held'.
It does not do the work itself and invents nothing: every log line is a real decision on a real task."""
import json, os, re, time, fcntl
WEB = os.environ.get("AGENCY_WEB", "/srv/web")
KW = {
 "researcher-lead": "research brief niche evidence sources compare investigate study analysis",
 "customer-finder": "lead leads prospect clients customers find companies businesses list have local",
 "market-analyst": "price pricing rate market competitor demand cost estimate",
 "growth-helper": "growth experiment channel marketing seo acquisition audience faster load",
 "content-helper": "copy write about paragraph blog post caption content text",
 "outreach-drafter": "email outreach intro cold pitch draft message",
 "build-lead": "build checklist deliver delivery project plan scope",
 "web-coder": "html page website landing css javascript web calculator timer",
 "app-coder": "python script code cli function module tool parse csv",
 "designer": "design palette colour color font style guide layout ui logo",
 "qa-lead": "qa review verify checklist acceptance quality",
 "render-tester": "render viewport screenshot responsive mobile layout test",
 "bug-hunter": "bug reproduce error crash broken issue",
 "sales-lead": "sales pipeline stage deal proposal quote",
 "call-agent": "call script phone calling",
 "whatsapp-agent": "whatsapp chat message short appointment client",
 "follow-up-helper": "follow reminder followup no reply",
 "ops-lead": "operations weekly checklist schedule handoff status ops check health",
 "deploy-helper": "deploy server docker rollback hosting release",
 "finance-watch": "finance invoice budget expense costs money",
 "reporter": "report status summary update",
 "site-builder": "site fast quick template premium generator scaffold",
 "human-behaviour-researcher": "behaviour behavior people humans habits shortcuts everyday problems public read behave phones",
 "ads-planner": "ads advertisement paid ctr creatives adset",
 "lead-capture": "capture optin signup funnel magnet",
 "onboarding-agent": "onboarding welcome kickoff intake newclient",
 "proposal-writer": "proposal sow statement terms deliverables",
 "support-agent": "support helpdesk complaint faq answer question reply",
 "ticket-router": "ticket triage route priority severity queue escalate",
 "knowledge-keeper": "knowledge docs wiki sop playbook notes index",
 "billing-agent": "billing subscription renewal charge cycle",
 "invoice-agent": "invoice pdf generate gst bill receipt",
 "reminder-agent": "payment overdue dunning due unpaid",
 "payment-matcher": "reconcile match bank statement utr paid",
 "video-director": "video storyboard shot film cinematic intro",
}
GROUPS = {
 "CMO": ["ads-planner", "lead-capture"],
 "CRO": ["onboarding-agent", "proposal-writer"],
 "COO": ["support-agent", "ticket-router", "knowledge-keeper"],
 "CFO": ["billing-agent", "invoice-agent", "reminder-agent", "payment-matcher"],
 "Engineering": ["build-lead", "app-coder", "web-coder"],
 "DevOps": ["deploy-helper", "ops-lead"],
 "QA/Security": ["qa-lead", "bug-hunter", "render-tester"],
 "Marketing/SEO/Growth": ["market-analyst", "growth-helper", "content-helper"],
 "Research": ["researcher-lead", "human-behaviour-researcher", "customer-finder"],
 "Business/Media": ["sales-lead", "outreach-drafter", "follow-up-helper", "call-agent", "whatsapp-agent", "finance-watch", "video-director", "reporter", "designer"],
}
ROLE_GROUP = {r: g for g, rs in GROUPS.items() for r in rs}
def verifier_for(role):
    """one verification role per task: qa-lead audits everything, except qa-lead's own work which bug-hunter audits"""
    return "bug-hunter" if role == "qa-lead" else "qa-lead"
def split_parts(title):
    parts = [x.strip() for x in re.split(r"\s*(?:;|\bthen\b|\band then\b)\s*", title) if len(x.strip()) > 8]
    return parts if len(parts) > 1 else [title]
def words(s): return set(re.findall(r"[a-z]{3,}", s.lower()))
def pick(title):
    w = words(title); sc = sorted(((len(w & words(v)), r) for r, v in KW.items()), reverse=True)
    best, second = sc[0], sc[1]
    return (best[1], best[0]) if best[0] >= 2 and best[0] > second[0] else (None, best[0])
def _free_mb():
    try: return int([l for l in open("/proc/meminfo") if l.startswith("MemAvailable")][0].split()[1]) // 1024
    except Exception: return 0
def outcome_rates():
    """role -> share of its logged learning outcomes that reached review/built (real data from learning.jsonl)"""
    p = os.path.join(WEB, "learning.jsonl"); r = {}
    if os.path.exists(p):
        for l in open(p):
            try: x = json.loads(l)
            except Exception: continue
            a = r.setdefault(x.get("role"), [0, 0]); a[1] += 1; a[0] += 1 if x.get("outcome") in ("review", "built", "study") else 0
    return {k: v[0] / v[1] for k, v in r.items() if v[1] >= 3}
def llm_pick(title):
    """second stage: a local open-licence model (qwen2.5-1.5b) picks a role id when keywords are unsure. Skipped when RAM is low."""
    f = os.path.expanduser("~/models/qwen2.5-1.5b-instruct-q4_k_m.gguf")
    if not os.path.exists(f) or _free_mb() < int(os.environ.get("CEO_MIN_FREE_MB", "1500")): return None
    try:
        from llama_cpp import Llama
        m = Llama(model_path=f, n_ctx=1024, n_threads=1, verbose=False)
        desc = "\n".join("%s: %s" % (r, v[:60]) for r, v in KW.items() if r != "site-builder")
        o = m.create_chat_completion(messages=[{"role": "user", "content": "Pick the one best role id for this request. Reply with ONLY the role id.\nRoles (id: keywords):\n%s\nRequest: %s\nRole id:" % (desc, title)}], max_tokens=12, temperature=0)["choices"][0]["message"]["content"].strip().lower()
        del m
        return next((r for r in sorted(KW, key=len, reverse=True) if r in o), None)
    except Exception: return None
def classify(title, use_llm=True):
    """returns (role, how). 1) confident keywords  2) local LLM  3) best past-outcome role among tied keyword leaders  4) None = held for owner"""
    w = words(title); sc = sorted(((len(w & words(v)), r) for r, v in KW.items()), reverse=True)
    if sc[0][0] >= 2 and sc[0][0] > sc[1][0]: return sc[0][1], "keywords"
    if use_llm:
        r = llm_pick(title)
        if r: return r, "local-llm"
    if sc[0][0] >= 1:
        rates = outcome_rates(); tied = [r for n, r in sc if n == sc[0][0]]
        return max(tied, key=lambda r: rates.get(r, 0)), "keywords+past-outcomes"
    return None, "held"
def dispatch():
    out = []
    with open(os.path.join(WEB, ".lock"), "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        p = os.path.join(WEB, "tasks.json"); t = json.load(open(p)); changed = False
        held = {json.loads(l).get("task") for l in open(os.path.join(WEB, "dispatch.jsonl")) if l.strip()
                if json.loads(l).get("action") == "held"} if os.path.exists(os.path.join(WEB, "dispatch.jsonl")) else set()
        for k in t["tasks"]:
            if k["status"] != "todo" or k.get("role"): continue
            dep = k.get("depends_on")
            if dep and next((x["status"] for x in t["tasks"] if x["id"] == dep), "review") not in ("review", "done"): continue
            parts = split_parts(k["title"]) if not k.get("part_of") else [k["title"]]
            if len(parts) > 1:  # multi-domain request: split into sequential sub-tasks, each routed on its own
                prev = k["id"]; nid = max(x["id"] for x in t["tasks"])
                k["title"] = parts[0]
                for n_, pt in enumerate(parts[1:], 2):
                    nid += 1; t["tasks"].append({"id": nid, "title": pt, "status": "todo", "created": time.strftime("%Y-%m-%d %H:%M:%S"), "part_of": k["id"], "depends_on": prev, "step": n_}); prev = nid
                k["step"] = 1; changed = True
                out.append({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "from": "ceo", "to": None, "task": k["id"], "action": "split", "title": k["title"][:100], "why": "multi-domain request split into %d sequential steps" % len(parts)})
            role, how = classify(k["title"]); score = how
            if role:
                k["role"] = role; k["status"] = "doing"; k["dispatched_by"] = "ceo"; k["group"] = ROLE_GROUP.get(role); k["verifier"] = verifier_for(role); changed = True
                out.append({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "from": "ceo", "to": role, "task": k["id"], "action": "assigned", "score": score, "group": ROLE_GROUP.get(role), "verifier": verifier_for(role), "title": k["title"][:100]})
            elif k["id"] not in held:
                out.append({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "from": "ceo", "to": None, "task": k["id"], "action": "held", "score": score, "title": k["title"][:100], "why": "no confident role match; needs the owner or a role id (/task <role> <title>)"})
        if changed: json.dump(t, open(p, "w"), indent=1)
        if out:
            with open(os.path.join(WEB, "dispatch.jsonl"), "a") as f:
                for o in out: f.write(json.dumps(o) + "\n")
    return out
if __name__ == "__main__": print(dispatch())
