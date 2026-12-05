"""Enquiry -> fields {service,date(ISO),city,guests,budget,name}. LLM (our free router) proposes, regex checks/fills, code validates.
Anything the LLM returns that cannot be found in the customer's text (city, number) is dropped, so it cannot invent details."""
import re, json, os, sys, datetime
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
MON = {"jan":1,"january":1,"जनवरी":1,"feb":2,"february":2,"फरवरी":2,"mar":3,"march":3,"मार्च":3,"apr":4,"april":4,"अप्रैल":4,"may":5,"मई":5,"jun":6,"june":6,"जून":6,"jul":7,"july":7,"जुलाई":7,"aug":8,"august":8,"अगस्त":8,"sep":9,"sept":9,"september":9,"सितंबर":9,"oct":10,"october":10,"अक्टूबर":10,"nov":11,"november":11,"नवंबर":11,"dec":12,"december":12,"दिसंबर":12}
DEV = str.maketrans("०१२३४५६७८९", "0123456789")
def _year(d, m, today, y=None):
    if y: y = y + 2000 if y < 100 else y
    else:
        y = today.year
        try:
            if datetime.date(y, m, d) < today: y += 1
        except ValueError: return None
    try: return datetime.date(y, m, d).isoformat()
    except ValueError: return None
def rx_date(t, today):
    t = t.lower().translate(DEV)
    names = "|".join(sorted(MON, key=len, reverse=True))
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\s*(?:of\s+)?(%s)(?![a-z])(?:\s*,?\s*(\d{4}))?" % names, t)
    if m: return _year(int(m.group(1)), MON[m.group(2)], today, int(m.group(3)) if m.group(3) else None)
    m = re.search(r"\b(%s)\s+(\d{1,2})(?:st|nd|rd|th)?\b(?:\s*,?\s*(\d{4}))?" % names, t)
    if m: return _year(int(m.group(2)), MON[m.group(1)], today, int(m.group(3)) if m.group(3) else None)
    m = re.search(r"(?<![\d.])(\d{1,2})[/\-](\d{1,2})(?:[/\-](\d{2,4}))?(?![\d.])", t) or re.search(r"(?<![\d.])(\d{1,2})\.(\d{1,2})\.(\d{2,4})(?![\d.])", t)
    if m: return _year(int(m.group(1)), int(m.group(2)), today, int(m.group(3)) if m.group(3) else None)
    return None
def rx_guests(t):
    t = t.translate(DEV).lower()
    m = re.search(r"(\d{2,5})\s*(?:guests?|log|people|persons?|pax|mehmaan|मेहमान|लोग|व्यक्ति)", t) or re.search(r"(?:guests?|log|mehmaan|मेहमान)\s*[:=\-]?\s*(\d{2,5})", t)
    return int(m.group(1)) if m else None
def rx_budget(t):
    t = t.translate(DEV).lower().replace(",", "")
    m = re.search(r"(?:budget|₹|rs\.?|inr)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(lakh|lac|l|k|hazar|हज़ार|लाख)?", t)
    if not m: m = re.search(r"(\d+(?:\.\d+)?)\s*(lakh|lac|k|hazar|हज़ार|लाख)\s*(?:budget|tak|तक)?", t)
    if not m: return None
    v = float(m.group(1)); u = m.group(2) or ""
    if u in ("lakh", "lac", "l", "लाख"): v *= 100000
    elif u in ("k", "hazar", "हज़ार"): v *= 1000
    return int(v) if v >= 1000 else None
def rx_city(t, cities):
    tl = t.lower()
    for c in cities:
        if c in tl: return c.title()
    return None
LLM_PROMPT = """Extract fields from this customer enquiry to a wedding vendor. Reply with ONLY one JSON object with keys:
service (photography|catering|other or null), date (YYYY-MM-DD or null; today is %s), city (string or null), guests (integer or null), budget (integer rupees or null), name (string or null).
Use null when the customer did not say it. Never guess. The text may be Hindi, Hinglish or English.
ENQUIRY: <<<%s>>>"""
def llm_extract(text, today):
    try:
        import providers
        out = providers.chat(LLM_PROMPT % (today.isoformat(), text[:1500]), tier="fast")
        s = out if isinstance(out, str) else (out.get("text") or out.get("content") or str(out))
        m = re.search(r"\{.*\}", s, re.S)
        return json.loads(m.group(0)) if m else {}
    except Exception as e:
        return {"_llm_error": str(e)[:80]}
def extract(text, card, today=None, use_llm=True):
    from engine import find_service
    today = today or datetime.date.today(); text = text or ""
    f = {"service": None, "date": rx_date(text, today), "city": rx_city(text, card.get("cities", {})), "guests": rx_guests(text), "budget": rx_budget(text), "name": None}
    sk = find_service(card, text)
    if sk: f["service"] = sk
    meta = {}
    if use_llm:
        L = llm_extract(text, today); meta["llm"] = "error" if "_llm_error" in L else "ok"
        tl = text.lower().translate(DEV)
        if not f["service"] and isinstance(L.get("service"), str) and L["service"] in card["services"]: f["service"] = L["service"]
        if not f["date"] and isinstance(L.get("date"), str):
            try:
                d = datetime.date.fromisoformat(L["date"])
                if d >= today and (str(d.day) in tl or str(d.day).zfill(2) in tl): f["date"] = d.isoformat()
            except Exception: pass
        if not f["city"] and isinstance(L.get("city"), str) and L["city"].strip() and L["city"].lower() in tl: f["city"] = L["city"].strip().title()
        if not f["guests"] and isinstance(L.get("guests"), int) and str(L["guests"]) in tl: f["guests"] = L["guests"]
        if not f["budget"] and isinstance(L.get("budget"), int): f["budget"] = L["budget"] if str(L["budget"])[:2] in tl.replace(",", "") else None
        if isinstance(L.get("name"), str) and L["name"].strip() and L["name"].lower() in tl: f["name"] = L["name"].strip().title()
    return f, meta
