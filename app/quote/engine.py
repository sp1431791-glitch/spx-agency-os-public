"""Quotation pricing engine. Plain code: every rupee comes from the vendor's rate card, never from an LLM.
price(card, f) -> {'ok':bool, 'missing':[...], 'options':[{name,includes,lines,total,advance}], 'notes':[...]}"""
import json, os, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
def load_card(name):
    p = name if os.path.isfile(name) else os.path.join(HERE, "ratecards", name if name.endswith(".json") else name + ".json")
    return json.load(open(p, encoding="utf-8"))
def find_service(card, text):
    t = (text or "").lower()
    for k, v in card["services"].items():
        if k == t or any(a.lower() in t for a in v.get("aliases", [])): return k
    return None
def missing(card, f):
    return [k for k in card.get("required", []) if not f.get(k)]
def inr(n):
    s = str(int(round(n)))
    if len(s) > 3:
        h, t = s[:-3], s[-3:]; parts = []
        while len(h) > 2: parts.insert(0, h[-2:]); h = h[:-2]
        if h: parts.insert(0, h)
        s = ",".join(parts) + "," + t
    return "Rs " + s
def price(card, f, today=None):
    today = today or datetime.date.today()
    miss = missing(card, f)
    if miss: return {"ok": False, "missing": miss, "options": [], "notes": []}
    sk = find_service(card, f["service"])
    if not sk: return {"ok": False, "missing": ["service"], "options": [], "notes": ["service not in rate card"]}
    sv = card["services"][sk]; notes = []; g = int(f["guests"]); opts = []
    try: d = datetime.date.fromisoformat(f["date"])
    except Exception: return {"ok": False, "missing": ["date"], "options": [], "notes": ["date not understood"]}
    if d < today: return {"ok": False, "missing": ["date"], "options": [], "notes": ["date is in the past"]}
    city = (f.get("city") or "").strip().lower(); travel = None
    if city in card.get("cities", {}): travel = card["cities"][city]
    else: notes.append(card.get("other_city_note", "City needs confirmation."))
    pk = card.get("peak"); peak = bool(pk and d.month in pk["months"])
    if sv["model"] == "packages":
        pk_list = [p for p in sv["packages"] if g <= p.get("max_guests", 10**9)]
        if not pk_list: notes.append("Guest count is above our listed packages. Needs a custom quote."); pk_list = []
        for p in pk_list[:2]:
            lines = [(p["name"], p["price"])]; opts.append({"name": p["name"], "includes": p["includes"], "lines": lines})
    else:
        if g < sv.get("min_guests", 0): notes.append("Minimum %d guests for catering." % sv["min_guests"]); g_eff = sv["min_guests"]
        else: g_eff = g
        for t in sv["tiers"]:
            opts.append({"name": t["name"], "includes": t["includes"], "lines": [("%s x %d guests @ %s" % (t["name"], g_eff, inr(t["per_guest"])), t["per_guest"] * g_eff)]})
    for o in opts:
        sub = sum(a for _, a in o["lines"])
        if peak: add = round(sub * pk["multiplier_pct"] / 100); o["lines"].append(("%s surcharge (%d%%)" % (pk["label"], pk["multiplier_pct"]), add))
        if travel: o["lines"].append(("Travel to %s" % f["city"].title(), travel))
        o["total"] = sum(a for _, a in o["lines"]); o["advance"] = round(o["total"] * card.get("advance_pct", 30) / 100)
    b = f.get("budget")
    if b and opts:
        cheapest = min(o["total"] for o in opts)
        if b < cheapest: notes.append("Your budget of %s is below our lowest option (%s). We can discuss what can be adjusted." % (inr(b), inr(cheapest)))
    return {"ok": bool(opts), "missing": [], "options": opts, "notes": notes, "service": sk, "peak": peak}
def render(card, f, res, lang="en"):
    """WhatsApp-ready text. Fixed template: numbers only from `res`."""
    L = ["Hello%s," % ((" " + f["name"]) if f.get("name") else ""), "Thank you for contacting %s. Here is your quotation:" % card["vendor"], ""]
    L.append("%s | %s | %s | %s guests" % (res["service"].title(), f["date"], f["city"].title(), f["guests"])); L.append("")
    for i, o in enumerate(res["options"], 1):
        L.append("Option %d: %s" % (i, o["name"])); L.append("Includes: " + o["includes"])
        for n, a in o["lines"]: L.append("  - %s: %s" % (n, inr(a)))
        L.append("  Total: %s | Advance to confirm: %s" % (inr(o["total"]), inr(o["advance"]))); L.append("")
    for n in res["notes"]: L.append("Note: " + n)
    L.append("This quote is valid for %d days and is subject to date availability. Reply to confirm or ask for changes." % card.get("valid_days", 7))
    return "\n".join(L)
