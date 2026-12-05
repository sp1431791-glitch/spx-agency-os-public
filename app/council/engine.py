#!/usr/bin/env python3
"""Council engine: a Python port of the roast-room council protocol (MIT, (c) 2026 AI Automation Society,
see LICENSE.roast-room-MIT) running on the agency's FREE provider router. No paid API.
Output is UNVERIFIED model output. Seats are AI personas built from public work, not the real people."""
import os, sys, re, json, time, threading, random
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import providers
SESS = os.path.expanduser("~/agency_deploy/council_sessions"); os.makedirs(SESS, exist_ok=True)
CAP = int(os.environ.get("COUNCIL_CAP", "2")); SEM = threading.Semaphore(CAP)
CUSTOM = os.path.join(HERE, "custom_seats.json")
DATE = lambda: time.strftime("%A %d %B %Y")
def now(): return time.strftime("%Y-%m-%d %H:%M:%S")
def seats():
    r = json.load(open(os.path.join(HERE, "roster.json")))["seats"]
    if os.path.exists(CUSTOM): r += json.load(open(CUSTOM))
    return {s["key"]: s for s in r}
def llm(prompt, tries=5):
    last = None
    for i in range(tries):
        with SEM:
            try: return providers.chat(prompt, route="council", timeout=120)[1]
            except Exception as e:
                last = str(e); open("/tmp/council.log", "a").write(f"{now()} llm try {i}: {last[:240]}\n")
        time.sleep(15 * (i + 1) + random.random() * 5)
    raise RuntimeError("provider failed: " + (last or "")[:200])
def persona(key):
    p = os.path.join(HERE, "agents", f"council-{key}.md")
    if os.path.exists(p):
        t = open(p).read(); t = t.split("---", 2)[-1]
        t = re.sub(r"## Your brain.*?(?=\n## )", "", t, flags=re.S)  # brain is inlined below
        return t.strip()
    s = seats()[key]
    return f"You hold the {s['pillar']} seat. Reason and talk in the style of {s['name']}'s public teachings. You are an AI persona, not the real person."
STOP = set("the a an and or of to in is it for on with that this we i you my your be are as at by from will should do can not what how who which if so but have has had".split())
def words(t): return [w for w in re.findall(r"[a-z]{3,}", t.lower()) if w not in STOP]
def chunks(path):
    t = open(path).read(); parts = re.split(r"\n(?=#{1,3} |\*\*\d+\.)", t)
    return [p for p in parts if len(p.strip()) > 40]
CTX = int(os.environ.get("COUNCIL_CTX", "4500"))
def brain(key, query="", budget=None):
    budget = budget or CTX
    """Retrieval over the FULL brain: _hot + voice always, then best keyword-matching chunks. Brain files stay whole on disk."""
    d = os.path.join(HERE, "brains_full", key)
    if not os.path.isdir(d): return ""
    rd = lambda f: open(os.path.join(d, f)).read() if os.path.exists(os.path.join(d, f)) else ""
    out = ["## HOT\n" + rd("_hot.md")[:min(2200, budget // 2)], "## VOICE\n" + rd("voice.md")[:min(900, budget // 5)]]; used = sum(len(x) for x in out)
    q = set(words(query)); cand = []
    for f in ("frameworks.md", "positions.md", "principles.md", "stories.md"):
        p = os.path.join(d, f)
        if not os.path.exists(p): continue
        for c in chunks(p):
            w = words(c); sc = sum(1 for x in w if x in q) / (len(w) ** 0.5 + 1)
            cand.append((sc, f, c))
    cand.sort(key=lambda x: -x[0])
    for sc, f, c in cand:
        if used + min(len(c), 1400) > budget: continue
        out.append(f"## {f} (retrieved)\n{c[:1400]}"); used += min(len(c), 1400)
        if used > budget: break
    return "\n\n".join(out)
def full_corpus(key):
    d = os.path.join(HERE, "brains_full", key)
    return " ".join(open(os.path.join(d, f)).read() for f in os.listdir(d)) if os.path.isdir(d) else ""
def seat_prompt(key, rnd, brief, extra, weight, reason):
    s = seats()[key]
    rp = open(os.path.join(HERE, "ref", "round-prompts.md")).read()
    m = re.search(r"## Round %d.*?```\n(.*?)```" % rnd, rp, re.S)
    shape = m.group(1) if m else ""
    shape = re.sub(r"Repo root:.*?\n", "", shape); shape = re.sub(r"Read[^\n]*\n", "", shape)
    shape = shape.replace("[SEAT]", s["short"]).replace("[pillar]", s["pillar"]).replace("[dimension]", s["dimension"]).replace("[w]", str(weight)).replace("[one-line reason]", reason)
    return (f"Today is {DATE()}.\n{persona(key)}\n\nYou are an AI persona, not the real person. Use ONLY the brain below for facts about your expert. Quote only lines that appear verbatim in it, with their source id.\n\n=== YOUR BRAIN (retrieved excerpts of your full brain) ===\n{brain(key, brief)}\n=== END BRAIN ===\n\n"
            f"=== THE BRIEF ===\n{brief}\n\n{extra}\n\n=== TASK ===\n{shape}\nYour weight: {weight}/3 ({reason}).")
def field(card, name):
    m = re.search(name + r"\s*:\s*(.+)", card); return m.group(1).strip() if m else ""
def parse(card, opts):
    sc = {}
    line = field(card, "OPTION SCORES")
    for o in opts:
        m = re.search(r"\b%s\b[^0-9\n]{0,6}(\d+(?:\.\d+)?)\s*/\s*10" % re.escape(o), line) or re.search(r"\b%s\b\D{0,4}(\d+(?:\.\d+)?)" % re.escape(o), line)
        sc[o] = min(10.0, float(m.group(1))) if m else None
    num = lambda n: (lambda m: float(m.group(1)) if m else None)(re.search(r"(\d+(?:\.\d+)?)", field(card, n)))
    return {"scores": sc, "stance": field(card, "STANCE"), "pillar": num("PILLAR SCORE"), "conf": num("CONFIDENCE"),
            "ruin": (re.search(r"none|possible|likely", field(card, "RUIN RISK")) or [""])[0] if field(card, "RUIN RISK") else "",
            "door": (re.search(r"one-way|two-way", field(card, "DOOR")) or [""])[0] if field(card, "DOOR") else ""}
def score(cards, weights, opts):
    out = {}
    for o in opts:
        num = den = 0
        for k, c in cards.items():
            v = c["scores"].get(o)
            if v is not None: num += weights[k] * v; den += weights[k]
        out[o] = round(num / den, 1) if den else None
    return out
def band(x): return "GO" if x >= 7.5 else "GO WITH CONDITIONS" if x >= 6 else "RESHAPE" if x >= 4.5 else "DON'T DO IT"
def check_quotes(text, keys):
    """Return (text with unverified attributed quotes removed, list of removed)."""
    corpus = " ".join(full_corpus(k) for k in keys).lower(); corpus = re.sub(r"\s+", " ", corpus)
    removed = []
    def f(m):
        q = re.sub(r"\s+", " ", m.group(1)).lower().strip(" .,")
        if len(q) < 25 or q in corpus: return m.group(0)
        removed.append(m.group(1)); return "[unverified quote removed]"
    return re.sub(r'"([^"\n]{25,300})"\s*\((?:S\d+[^)]*)\)', f, text), removed
class Session:
    def __init__(s, sid): s.sid = sid; s.dir = os.path.join(SESS, sid); os.makedirs(s.dir, exist_ok=True)
    def w(s, name, data):
        p = os.path.join(s.dir, name); open(p, "w").write(data if isinstance(data, str) else json.dumps(data, indent=1))
    def r(s, name, d=None):
        try: return open(os.path.join(s.dir, name)).read()
        except Exception: return d
    def status(s, **kw):
        st = json.loads(s.r("status.json", "{}")); st.update(kw, updated=now()); s.w("status.json", st)
def recommend(decision, options):
    ss = seats(); lines = "\n".join(f"{k}: {v['name']} ({v['pillar']}): {v['question']}" for k, v in ss.items())
    p = f"Pick a council board of 5 to 7 seats for this decision. Include every seat whose pillar the decision touches, one seat that guards the downside (money/risk), and one most likely to disagree. Reply with ONLY JSON: {{\"seats\":{{\"key\":{{\"weight\":1-3,\"why\":\"one line\"}}}}}}.\nDECISION: {decision}\nOPTIONS: {options}\nSEATS:\n{lines}"
    t = llm(p); m = re.search(r"\{.*\}", t, re.S)
    try: sel = json.loads(m.group(0))["seats"]; sel = {k: v for k, v in sel.items() if k in ss}
    except Exception: sel = {}
    if len(sel) < 3: sel = {k: {"weight": 2, "why": "default board"} for k in json.load(open(os.path.join(HERE, "roster.json")))["default"]}
    return sel
def run(sid, decision, opts, business, board, mode="full"):
    S = Session(sid); ss = seats(); keys = list(board)
    brief = f"DECISION: {decision}\nOPTIONS: " + "; ".join(f"{o}" for o in opts) + f"\nBUSINESS CONTEXT (as given, unverified): {business or 'none given (assumed)'}"
    W = {k: int(board[k].get("weight", 2)) for k in keys}
    S.w("brief.md", brief); S.w("council.json", {"decision": decision, "options": opts, "board": board, "mode": mode, "seats": {k: ss[k] for k in keys}})
    S.status(state="running", round=0, mode=mode, label="AI personas built from public work, not the real people. UNVERIFIED model output.")
    O = [chr(65 + i) for i in range(len(opts))]; brief = f"DECISION: {decision}\nOPTIONS:\n" + "\n".join(f"{O[i]}. {o}" for i, o in enumerate(opts)) + f"\nBUSINESS CONTEXT (as given, unverified): {business or 'none given (assumed)'}"
    rounds = 2 if mode == "quick" else 3; cards = {}; texts = {}
    def seatcall(k, rnd, extra):
        try: t = llm(seat_prompt(k, rnd, brief, extra, W[k], board[k].get("why", "")))
        except Exception as e: t = f"SEAT: {ss[k]['short']}\n[seat failed: {e}]"
        return k, t
    extra = ""
    for rnd in range(1, rounds + 1):
        S.status(round=rnd, state="running")
        if rnd == 3:
            extra = "=== DRAFT RESOLUTION ===\n" + S.r("draft-resolution.md", "") + "\n\nYour own round-2 card:\n"
        with ThreadPoolExecutor(CAP) as ex:
            res = list(ex.map(lambda k: seatcall(k, rnd, extra + (texts.get((k, rnd - 1), "") if rnd == 3 else extra_r2(texts, rnd, keys, ss, k))), keys))
        for k, t in res:
            texts[(k, rnd)] = t; cards.setdefault(rnd, {})[k] = parse(t, O)
        S.w(f"round-{rnd}.md", "\n\n".join(f"## {ss[k]['short']}\n{t}" for k, t in res) )
        S.status(**{f"round{rnd}_done": now()})
        if rnd == 1:
            cr = llm("Today is " + DATE() + ". Use only dates after today. You are the Chair. Do not argue a side. From these round-1 cards, list the one to three cruxes (underlying disagreements), with the seats on each side, one short block each. If every seat agrees, make the strongest unargued alternative a crux.\n\n" + brief + "\n\n" + S.r("round-1.md"))
            S.w("cruxes.md", cr)
        if rnd == 2 and rounds == 3:
            sc = score(cards[2], W, O); best = max(O, key=lambda o: sc[o] or 0)
            d = llm("Today is " + DATE() + ". Use only dates after today. You are the Chair. Write a draft resolution: the recommended option (" + best + ", from weighted round-2 scores " + str(sc) + "), up to five checkable conditions (number, date, or test), next steps with dates, the cheapest test, and kill criteria. Weigh arguments, not headcount. Plain English, no em dashes.\n\n" + brief + "\n\nCruxes:\n" + S.r("cruxes.md", "") + "\n\nRound 2:\n" + S.r("round-2.md"))
            S.w("draft-resolution.md", d)
    last = cards[rounds]; sc = score(last, W, O)
    rec = max(O, key=lambda o: sc[o] if sc[o] is not None else -1); recscore = sc[rec] or 0
    vals = [c["scores"].get(rec) for c in last.values() if c["scores"].get(rec) is not None]; spread = round(max(vals) - min(vals), 1) if vals else 0
    confs = [c["conf"] for c in last.values() if c["conf"]]
    if not confs and rounds > 1:
        confs = [c["conf"] for c in cards.get(rounds - 1, {}).values() if c["conf"]]
    avg = sum(confs) / len(confs) if confs else None
    conf = max(1, min(10, round(avg * (2 if avg <= 5 else 1))) - (1 if spread >= 5 else 0)) if avg else None
    label = band(recscore); ov = []
    ruin = [ss[k]["short"] for k, c in last.items() if c["ruin"] == "likely"]
    if ruin and label in ("GO", "GO WITH CONDITIONS"): label = "RESHAPE"; ov.append("Ruin cap: " + ", ".join(ruin) + " ended at RUIN RISK likely.")
    oneway = sum(1 for c in last.values() if c["door"] == "one-way") > len(last) / 2
    if oneway and spread >= 4 and label == "GO": label = "GO WITH CONDITIONS"; ov.append("One-way door cap: spread " + str(spread) + ".")
    missing = [ss[k]["short"] for k, c in last.items() if all(v is None for v in c["scores"].values())]
    math = "\n".join(f"{o}: " + " + ".join(f"{W[k]}x{last[k]['scores'][o]}" for k in keys if last[k]["scores"].get(o) is not None) + f" = {sc[o]}" for o in O)
    verdict_json = {"label": label, "recommended": rec, "option": opts[O.index(rec)], "scores": sc, "spread": spread, "confidence": conf, "overrides": ov, "seats_without_scores": missing,
                    "seats": {k: {"name": ss[k]["name"], "short": ss[k]["short"], "weight": W[k], **last[k]} for k in keys}, "math": math, "decision": decision, "options": opts, "date": now()}
    allt = "\n\n".join(f"{ss[k]['short']}: {texts[(k, rounds)]}" for k in keys)
    rep = llm("Today is " + DATE() + ". Use only dates after today. You are the Chair. Write the verdict report in plain English, under 700 words, no em dashes, no filler. Sections: The call (one or two sentences naming the option), Why the council landed here (3 to 5 bullets tagged with seat), Where they fought, Minority report, Conditions (checkable), What to do next (3 steps, dated), Cheapest test, Kill criteria. Use ONLY the final cards and numbers below; do not invent numbers or quotes. The numbers are fixed: verdict " + label + ", option " + rec + ", scores " + str(sc) + ".\n\nBRIEF:\n" + brief + "\n\nFINAL CARDS:\n" + allt)
    rep, removed = check_quotes(rep, keys)
    md = f"# Council: {decision}\n\n{now()} | Seats: {', '.join(ss[k]['short'] for k in keys)} | Rounds: {rounds} | Mode: {mode}\n\n> AI personas built from public work, not the real people. UNVERIFIED model output, advice only.\n\n## Verdict: {label}\n\nRecommended: {rec}. {opts[O.index(rec)]}\n\nOption scores: " + " | ".join(f"{o} {sc[o]}" for o in O) + f" | Spread {spread} | Confidence {conf}/10\n" + ("\n".join(ov) + "\n" if ov else "") + ("Seats with no parsable scores: " + ", ".join(missing) + "\n" if missing else "") + f"\nMath:\n```\n{math}\n```\n\n{rep}\n" + (f"\n(Chair note: {len(removed)} unverified quote(s) removed.)\n" if removed else "")
    S.w("verdict.md", md); S.w("verdict.json", {**verdict_json, "report": rep, "removed_quotes": len(removed)})
    S.status(state="done", finished=now())
def extra_r2(texts, rnd, keys, ss, me):
    if rnd == 1: return ""
    return "=== ROUND 1 CARDS (all seats) ===\n" + "\n\n".join(f"## {ss[k]['short']}\n{texts[(k, 1)]}" for k in keys) + "\n\n=== CHAIR CRUXES ===\n" + open(os.path.join(SESS, CUR[0], "cruxes.md")).read() + "\n"
CUR = [""]
def start(decision, opts, business, board, mode="full"):
    sid = time.strftime("%Y%m%d-%H%M%S") + "-" + re.sub(r"[^a-z0-9]+", "-", decision.lower())[:30].strip("-"); CUR[0] = sid
    threading.Thread(target=lambda: _safe(sid, decision, opts, business, board, mode), daemon=True).start(); return sid
def _safe(*a):
    try: run(*a)
    except Exception as e: Session(a[0]).status(state="failed", error=str(e)[:300])
if __name__ == "__main__":
    d = " ".join(sys.argv[2:]) or "Should I raise my tuition price from 500 to 700 rupees per month?"
    b = {k: {"weight": 2, "why": "test"} for k in sys.argv[1].split(",")}
    sid = start(d, ["Raise to 700", "Keep at 500", "Raise to 600"], "small tuition centre, 40 students (assumed)", b, "quick")
    while json.loads(Session(sid).r("status.json", "{}")).get("state") in (None, "running"): time.sleep(5)
    print(sid, Session(sid).r("status.json"))

# ---- ARENA mode (concept from reel @CASTT.AI, 2026-12-01): many rival answers with DIFFERENT approaches,
# rivals attack each other, a judge picks the survivor. MANUAL / FLAG-GATED, never default.
# Cost: 2N+1 provider calls (N=4 -> 9 calls) on the council route (Gemini quota), so the server requires an explicit arena:true.
APPROACHES = ["Conservative: minimise downside and cost, proven methods only.",
              "Aggressive: maximise upside and speed, accept calculated risk.",
              "Contrarian: question the premise, argue the opposite of the obvious answer.",
              "Customer-first: start from what the client or buyer actually feels and needs.",
              "Numbers-first: start from cost, price, margin and a checkable test."]
def arena(sid, question, business="", n=4):
    S = Session(sid); n = max(3, min(5, n)); ap = APPROACHES[:n]
    S.w("brief.md", f"QUESTION: {question}\nCONTEXT (unverified): {business or 'none'}")
    S.status(state="running", mode="arena", label="ARENA mode, UNVERIFIED model output, manual flag only.")
    base = f"Today is {DATE()}. QUESTION: {question}\nCONTEXT (as given, unverified): {business or 'none given'}\n"
    def gen(i):
        try: return llm(base + f"Answer using ONLY this approach: {ap[i]}\nUnder 250 words, concrete, no em dashes. State assumptions plainly.")
        except Exception as e: return f"[rival failed: {str(e)[:120]}]"
    with ThreadPoolExecutor(CAP) as ex: answers = list(ex.map(gen, range(n)))
    S.w("arena-answers.md", "\n\n".join(f"## Rival {i+1} ({ap[i].split(':')[0]})\n{a}" for i, a in enumerate(answers))); S.status(stage="answers_done")
    def crit(i):
        j = (i + 1) % n
        try: return llm(base + f"You are Rival {i+1}. Attack Rival {j+1}'s answer: find its 3 weakest points (factual gaps, hidden risk, unchecked assumption). One line each, then one line: SURVIVES or FALLS.\n\nRIVAL {j+1} ANSWER:\n{answers[j]}")
        except Exception as e: return f"[critique failed: {str(e)[:120]}]"
    with ThreadPoolExecutor(CAP) as ex: crits = list(ex.map(crit, range(n)))
    S.w("arena-critiques.md", "\n\n".join(f"## Rival {i+1} attacks Rival {(i+1)%n+1}\n{c}" for i, c in enumerate(crits))); S.status(stage="critiques_done")
    allx = "\n\n".join(f"RIVAL {i+1} ({ap[i].split(':')[0]}):\n{answers[i]}\nATTACK ON IT (by Rival {(i-1)%n+1}):\n{crits[(i-1)%n]}" for i in range(n))
    try: verdict = llm(base + "You are the Judge. Pick the one answer that best survived attack, or say which parts of two to combine. Output: WINNER: Rival N, then 4 plain lines why, the strongest surviving objection, and the cheapest test. No invented numbers.\n\n" + allx)
    except Exception as e: verdict = f"[judge failed: {str(e)[:150]}]"
    S.w("arena-verdict.md", f"# Arena: {question}\n\n{now()} | {n} rivals | UNVERIFIED model output, advice only\n\n{verdict}\n")
    S.status(state="done", finished=now(), stage="judged")
def start_arena(question, business="", n=4):
    sid = "arena-" + time.strftime("%Y%m%d-%H%M%S") + "-" + re.sub(r"[^a-z0-9]+", "-", question.lower())[:24].strip("-")
    def _a():
        try: arena(sid, question, business, n)
        except Exception as e: Session(sid).status(state="failed", error=str(e)[:300])
    threading.Thread(target=_a, daemon=True).start(); return sid
