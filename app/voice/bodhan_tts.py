"""Bodhan Indic-Speak client. Key is read from the vault file (never printed, never stored in code). ~Rs 6 per 10,000 characters; Rs 10 free credit on signup.
speak(text, voice, style, out) -> wav path. say_long() splits at sentence ends (about 1-2 sentences per request is best) and joins with short silence."""
import json, urllib.request, urllib.error, time, re, wave, glob, os
def key():
    for p in glob.glob(os.path.expanduser("~/.vault/bodhan-api-key-agency-tts-*/password")): return open(p).read().strip()
    raise RuntimeError("vault key file missing: run tools vault write-file for 'Bodhan API key agency-tts'")
def speak(text, voice="Amit", style="happy", out="out.wav", lang="hi", timing=False):
    ins = {"lang": lang}
    if style: ins["style"] = style
    body = json.dumps({"model": "indic-speak", "input": text, "voice": voice, "instructions": json.dumps(ins)}).encode()
    r = urllib.request.Request("https://api.bodhan.ai/v1/audio/speech", body, {"Authorization": "Bearer " + key(), "Content-Type": "application/json"})
    t0 = time.time(); resp = None
    for wait in (0, 4, 8, 16):
        time.sleep(wait)
        try: resp = urllib.request.urlopen(r, timeout=90); break
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
    if resp is None: raise RuntimeError("Bodhan rate limit (429) after retries")
    first = resp.read(4096); t1 = time.time(); rest = resp.read(); t2 = time.time()
    open(out, "wb").write(first + rest)
    return (out, round(t1 - t0, 2), round(t2 - t0, 2), len(first + rest)) if timing else out
def split_sentences(t): return [s.strip() for s in re.split(r"(?<=[.!?।])\s+", t) if s.strip()]
def join_wavs(paths, out, gap_ms=250):
    ws = [wave.open(p, "rb") for p in paths]; p0 = ws[0].getparams()
    o = wave.open(out, "wb"); o.setparams(p0)
    sil = b"\x00" * int(p0.framerate * gap_ms / 1000) * p0.sampwidth * p0.nchannels
    for i, w in enumerate(ws):
        o.writeframes(w.readframes(w.getnframes()))
        if i < len(ws) - 1: o.writeframes(sil)
    o.close()
def say_long(text, voice="Amit", style="happy", out="long.wav", gap_ms=250):
    parts = []
    for i, s in enumerate(split_sentences(text)):
        p = "/tmp/_seg%d.wav" % i; speak(s, voice, style, p); parts.append(p)
    join_wavs(parts, out, gap_ms); return out
