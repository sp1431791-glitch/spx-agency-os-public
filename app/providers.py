"""Provider router. Add a provider = add a JSON entry + put key in vault; no code change."""
import json, os, time, urllib.request, urllib.error
CFG = os.environ.get("PROVIDERS_FILE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "providers.json"))
def load(): return json.load(open(CFG))
def key_for(p):
    r = p.get("key_ref")
    if not r: return None
    v = os.environ.get(r.split(":",1)[1].upper())  # injected from vault at deploy
    if not v and p.get("key_file") and os.path.exists(p["key_file"]):
        v = open(p["key_file"]).read().strip()  # vault write-file copy, mode 0600, never printed
    return v
def reachable(p):
    try:
        urllib.request.urlopen(p['base_url']+('/models' if p['type']=='openai-compatible' else ''),timeout=2);return True
    except urllib.error.HTTPError: return True
    except Exception: return False
def available(cfg=None, probe=False):
    cfg = cfg or load(); out=[]
    for p in cfg["providers"]:
        if not p["enabled"]: continue
        if p.get("key_ref") and not key_for(p): continue
        if probe and not p.get('key_ref') and not reachable(p): continue
        out.append(p["id"])
    return out
# ---- Cost control (idea source: reel @RRCTECHNOLOGIES, 2026-12-01; free local implementation, no RRC product) ----
CACHE_DIR = os.environ.get("PROVIDER_CACHE", os.path.expanduser("~/agency_deploy/app/cache"))
CACHE_TTL = int(os.environ.get("PROVIDER_CACHE_TTL", str(12*3600)))   # seconds
CACHE_MAX = int(os.environ.get("PROVIDER_CACHE_MAX", "300"))          # entries
CTX_MAX = int(os.environ.get("PROVIDER_CTX_MAX", "12000"))            # chars; head+tail kept, middle trimmed
CACHEABLE = ("default", "coding")   # never cache council/arena: variety and same-day dates matter there
def _llog(outcome, note):
    try:
        web = os.environ.get("AGENCY_WEB", "/srv/web"); os.makedirs(web, exist_ok=True)
        open(os.path.join(web, "learning.jsonl"), "a").write(json.dumps({"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "role": "router", "task": "cost control", "source": "auto", "outcome": outcome, "lesson": note[:300]}) + "\n")
    except Exception: pass
def _ckey(prompt, route, tier):
    import hashlib
    norm = " ".join(prompt.lower().split())
    return hashlib.sha256((route + "|" + (tier or "") + "|" + norm).encode()).hexdigest()
def _cget(key):
    try:
        f = os.path.join(CACHE_DIR, key + ".json")
        if time.time() - os.path.getmtime(f) > CACHE_TTL: return None
        d = json.load(open(f))
        if d.get("txt"): _llog("cache-hit", "repeat query served from local cache, 1 provider call saved"); return d["pid"], d["txt"]
    except Exception: pass
    return None
def _cput(key, pid, txt):
    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        fs = sorted((os.path.join(CACHE_DIR, x) for x in os.listdir(CACHE_DIR) if x.endswith(".json")), key=os.path.getmtime)
        for x in fs[:-CACHE_MAX]: os.remove(x)
        json.dump({"pid": pid, "txt": txt, "ts": time.time()}, open(os.path.join(CACHE_DIR, key + ".json"), "w"))
    except Exception: pass
def _compress(prompt):
    if len(prompt) <= CTX_MAX: return prompt
    h = int(CTX_MAX * 0.6); t = CTX_MAX - h
    _llog("compress", "prompt trimmed %d -> %d chars (head+tail kept, middle dropped) instead of resending full context" % (len(prompt), CTX_MAX))
    return prompt[:h] + "\n\n...[middle trimmed: %d chars dropped to control context cost]...\n\n" % (len(prompt) - CTX_MAX) + prompt[-t:]
_HARD = ("analyze","analyse","design","architecture","debug","prove","step by step","trade-off","tradeoff","compare","plan ","why ")
def difficulty(prompt):
    """Cheap heuristic: 'easy' (short, no code, no reasoning words) goes to the fast/small model; everything else stays on the full model."""
    p = prompt.lower()
    if len(prompt) >= 500 or "```" in prompt or any(w in p for w in _HARD): return "hard"
    return "easy"
def chat(prompt, route="default", timeout=60, tier=None, effort=None):
    """effort: None | 'low' | 'medium' | 'high' = optional reasoning budget. Sent only to providers whose config sets supports_reasoning_effort (openai-compatible) or on gemini as a thinking-token budget. Default None keeps old behaviour."""
    prompt = _compress(prompt)
    # model-tier routing: easy prompts on the default route use the provider's fast/small models first
    if tier is None and route == "default" and difficulty(prompt) == "easy": tier = "fast"
    ck = _ckey(prompt, route, (tier or "") + "|" + (effort or ""))
    if route in CACHEABLE:
        hit = _cget(ck)
        if hit: return hit
    cfg = load(); byid={p["id"]:p for p in cfg["providers"]}; errs=[]
    for pid in cfg["routing"][route]:
        p=byid[pid]
        if pid not in available(cfg): continue
        try:
            if p["type"]=="openai-compatible":
                ms=list(p.get("models_fast") if (tier == "fast" and p.get("models_fast")) else p["models"])
                if p.get("rotate_models"): k=__import__("random").randrange(len(ms)); ms=ms[k:]+ms[:k]
                last=None
                for m in ms:
                    try:
                        req=urllib.request.Request(p["base_url"]+"/chat/completions",
                          json.dumps({"model":m,"messages":[{"role":"user","content":prompt}],**({"reasoning_effort":effort} if effort and p.get("supports_reasoning_effort") else {})}).encode(),
                          {"Content-Type":"application/json","User-Agent":"spx-agency/1.0",**({"Authorization":"Bearer "+key_for(p)} if key_for(p) else {})})
                        txt=json.load(urllib.request.urlopen(req,timeout=timeout))["choices"][0]["message"].get("content")
                        if txt:
                            rp = pid+":"+m if len(ms)>1 else pid
                            if route in CACHEABLE: _cput(ck, rp, txt)
                            return rp, txt
                        last="empty content from "+m
                    except Exception as e: last="%s: %s"%(m,e)
                raise RuntimeError(last)
            if p["type"]=="gemini":
                last=None
                for m in p["models"]:
                    try:
                        req=urllib.request.Request(f'{p["base_url"]}/v1beta/models/{m}:generateContent',json.dumps({"contents":[{"parts":[{"text":prompt}]},],**({"generationConfig":{"thinkingConfig":{"thinkingBudget":{"low":0,"medium":1024,"high":4096}[effort]}}} if effort in ("low","medium","high") and p.get("supports_thinking_budget") else {})}).encode(),{"Content-Type":"application/json","x-goog-api-key":key_for(p)})
                        txt = json.load(urllib.request.urlopen(req,timeout=timeout))["candidates"][0]["content"]["parts"][0]["text"]
                        if route in CACHEABLE: _cput(ck, pid+":"+m, txt)
                        return pid+":"+m, txt
                    except Exception as e: last="%s: %s"%(m,e)
                raise RuntimeError(last)
        except Exception as e: errs.append(f"{pid}: {e}")
    raise RuntimeError("no provider worked: "+"; ".join(errs))
if __name__=="__main__": print("available:", available())
