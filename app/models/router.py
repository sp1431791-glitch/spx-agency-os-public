#!/usr/bin/env python3
"""Local model router. Picks the fastest benchmarked open-licence model per task type from models_bench.jsonl
(real measured tok/s on THIS machine), loads it lazily (one at a time, RAM is small), and generates / streams.
Offline-capable: used as an automatic fallback when no online provider works. Weights live in ~/models (not shipped)."""
import json, os, socket, threading
HOME = os.path.expanduser("~/models"); REG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry.json")
BENCH = os.environ.get("BENCH_OUT", os.path.join(os.environ.get("AGENCY_WEB", "/tmp/sc"), "models_bench.jsonl"))
_L = threading.Lock(); _cur = {"id": None, "m": None}
def online(host="huggingface.co", port=443, t=3):
    try: socket.create_connection((host, port), t).close(); return True
    except Exception: return False
def table():
    reg = {m["id"]: m for m in json.load(open(REG))}; rows = []
    if os.path.exists(BENCH):
        for l in open(BENCH):
            r = json.loads(l)
            if r.get("status") == "ran" and r["id"] in reg and os.path.exists(os.path.join(HOME, reg[r["id"]]["file"])):
                rows.append({"id": r["id"], "kind": reg[r["id"]]["kind"], "file": reg[r["id"]]["file"], "chat": r["chat"]["tok_per_s"], "code": r["code"]["tok_per_s"], "first": r["chat"]["first_token_s"], "rss": r["peak_rss_mb"]})
    return rows
def pick(task="chat", max_rss=1300):
    """task: chat | summary | code. Fastest measured model that fits max_rss MB; code prefers a code model if it is within 40% of the fastest."""
    allr = table()
    if task == "code":  # quality first for code: a benchmarked code model wins whenever it ran here
        cs = [r for r in allr if r["kind"] == "code"]
        if cs: return max(cs, key=lambda r: r["code"])
    rows = [r for r in allr if r["rss"] <= max_rss] or allr
    if not rows: return None
    key = "code" if task == "code" else "chat"; best = max(rows, key=lambda r: r[key])
    if task == "code":
        cs = [r for r in rows if r["kind"] == "code" and r["code"] >= 0.6 * best["code"]]
        if cs: best = max(cs, key=lambda r: r["code"])
    return best
def _load(r):
    from llama_cpp import Llama
    if _cur["id"] != r["id"]:
        _cur["m"] = None; _cur["m"] = Llama(model_path=os.path.join(HOME, r["file"]), n_ctx=2048, n_threads=os.cpu_count() or 1, verbose=False); _cur["id"] = r["id"]
    return _cur["m"]
def stream(prompt, task="chat", max_tokens=300):
    r = pick(task)
    if not r: raise RuntimeError("no local model benchmarked yet")
    with _L:
        m = _load(r)
        for ch in m.create_chat_completion(messages=[{"role": "user", "content": prompt}], max_tokens=max_tokens, stream=True):
            t = ch["choices"][0]["delta"].get("content")
            if t: yield r["id"], t
def generate(prompt, task="chat", max_tokens=300):
    mid, out = None, []
    for mid, t in stream(prompt, task, max_tokens): out.append(t)
    return "local:" + str(mid), "".join(out)
if __name__ == "__main__":
    print(json.dumps({t: pick(t) for t in ("chat", "summary", "code")}, indent=1))
