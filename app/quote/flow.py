"""Auto-quotation flow. Owner pastes (or later: webhook delivers) a customer enquiry -> fields -> ask for missing -> priced draft -> approval card.
Nothing is ever sent to a customer. Approval card = owner accepts wording; sending stays manual (same policy as invoice_flow)."""
import json, os, sys, time, fcntl, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "bridge"))
import engine, extract, approvals
WEB = os.environ.get("AGENCY_WEB", "/tmp/sc"); STATE = os.path.join(WEB, "quote_state.json")
Q = {"service": "Kaunsi service chahiye (photography ya catering)? Which service do you need?", "date": "Event ki date kya hai? What is the event date?", "city": "Event kis city mein hai? Which city is the event in?", "guests": "Lagbhag kitne guests honge? About how many guests?"}
def _st():
    try: return json.load(open(STATE))
    except Exception: return {}
def _save(s): json.dump(s, open(STATE + ".tmp", "w")); os.replace(STATE + ".tmp", STATE)
def process(text, card_name="SAMPLE_photographer", conv="owner", reset=False, today=None, use_llm=True):
    """Returns dict: status 'need_info' (ask these) or 'draft' (card created). Fields merge across messages of the same conv."""
    card = engine.load_card(card_name); today = today or datetime.date.today()
    s = _st(); cur = {} if reset else s.get(conv, {})
    f, meta = extract.extract(text, card, today, use_llm)
    for k, v in f.items():
        if v: cur[k] = v
    s[conv] = cur; _save(s)
    miss = engine.missing(card, cur)
    if miss: return {"status": "need_info", "missing": miss, "fields": cur, "ask": "\n".join(Q[k] for k in miss if k in Q), "meta": meta}
    res = engine.price(card, cur, today)
    if not res["ok"]:
        bad = res["missing"] or ["service"]
        for k in bad: cur.pop(k, None)
        s[conv] = cur; _save(s)
        return {"status": "need_info", "missing": bad, "fields": cur, "ask": "\n".join(Q.get(k, k) for k in bad) + ("\n(" + "; ".join(res["notes"]) + ")" if res["notes"] else ""), "meta": meta}
    msg = engine.render(card, cur, res)
    aid = _card(msg, cur, card)
    s.pop(conv, None); _save(s)
    return {"status": "draft", "card": aid, "text": msg, "fields": cur, "result": res, "meta": meta}
def _card(text, f, card):
    p = os.path.join(WEB, "approvals.json")
    with open(os.path.join(WEB, ".approvals.lock"), "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        d = json.load(open(p)) if os.path.exists(p) else {"approvals": []}
        aid = "A-%04d" % (len(d["approvals"]) + 1)
        a = {"id": aid, "type": "whatsapp_send_draft", "kind": "Quotation draft", "title": "Quote " + str(f.get("service")), "role": "quote-bot", "to_phone": f.get("phone", "UNKNOWN"), "risk": "Money: a price quote to a customer. Check every number against your rate card.", "reason": "Customer enquiry (%s, %s, %s guests). Prices come from the rate card by code." % (f.get("date"), f.get("city"), f.get("guests")), "text": text, "attachment": None, "status": "awaiting_owner_approval", "created": time.strftime("%Y-%m-%d %H:%M:%S"), "note": "Nothing is sent by the agency. Approve = you accept the wording; you send it yourself."}
        a["hash"] = approvals.chash(a); d["approvals"].append(a)
        json.dump(d, open(p + ".tmp", "w"), indent=1); os.replace(p + ".tmp", p)
    approvals.audit({"action": "card_created", "card": aid, "kind": "quotation"}); return aid
if __name__ == "__main__":
    import argparse; ap = argparse.ArgumentParser(); ap.add_argument("text"); ap.add_argument("--card", default="SAMPLE_photographer"); ap.add_argument("--no-llm", action="store_true"); ap.add_argument("--reset", action="store_true")
    a = ap.parse_args(); r = process(a.text, a.card, reset=a.reset, use_llm=not a.no_llm)
    print(r["status"], r.get("card", ""), r.get("meta", "")); print(r.get("ask") or r["text"])
