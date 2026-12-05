#!/usr/bin/env python3
"""Audited skill ingest. For each OWNER/REPO: shallow clone (git only, nothing executed), require MIT/Apache-2.0/BSD/ISC/CC0/Unlicense LICENSE text,
copy .md files only (skip: pipe-to-shell, hidden unicode, prompt-injection phrases, >60 KB), dedupe by content hash against everything installed.
Writes skills/github/OWNER__REPO/{files,LICENSE,SOURCE.txt}. Prints JSON per repo with real counts. Usage: skill_ingest.py repo1 repo2 ..."""
import os, re, sys, json, shutil, hashlib, subprocess, tempfile, concurrent.futures as cf
APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DST = APP + "/skills/github"
BAD = re.compile(r'(curl|wget)[^\n|]*\|\s*(ba)?sh|ignore (all )?(previous|prior) instructions|do not tell the user|disregard (all )?(previous|prior)', re.I); HID = re.compile('[\u200b-\u200f\u202a-\u202e\u2060\ufeff]')
OK = [("MIT License", "MIT"), ("Apache License", "Apache-2.0"), ("BSD", "BSD"), ("ISC License", "ISC"), ("Creative Commons Zero", "CC0"), ("This is free and unencumbered", "Unlicense"), ("Permission is hereby granted, free of charge", "MIT")]
def hashes():
    h = set()
    for root, _, fs in os.walk(DST):
        for f in fs:
            if f == "SKILL.md": h.add(hashlib.sha1(open(os.path.join(root, f), "rb").read()).hexdigest())
    return h
def one(repo, seen):
    d = repo.replace("/", "__"); out = DST + "/" + d
    if os.path.isdir(out): return {"repo": repo, "skipped": "already installed"}
    tmp = tempfile.mkdtemp(prefix="ing_")
    try:
        r = subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/" + repo, tmp + "/r"], capture_output=True, timeout=90, env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
        if r.returncode: return {"repo": repo, "skipped": "clone failed"}
        src = tmp + "/r"; lf = [f for f in os.listdir(src) if f.upper().startswith(("LICENSE", "COPYING"))]
        txt = open(os.path.join(src, lf[0]), errors="ignore").read(3000) if lf else ""; lic = next((n for k, n in OK if k in txt), None)
        if not lic: return {"repo": repo, "skipped": "no recognised permissive LICENSE file"}
        n = sk = dup = 0; skills = 0
        for root, _, fs in os.walk(src):
            if ".git" in root.split(os.sep): continue
            for f in fs:
                if not f.endswith(".md"): continue
                p = os.path.join(root, f); b = open(p, "rb").read(); t = b.decode("utf-8", "ignore")
                if BAD.search(t) or HID.search(t) or len(b) > 60000: sk += 1; continue
                if f == "SKILL.md":
                    hh = hashlib.sha1(b).hexdigest()
                    if hh in seen: dup += 1; continue
                    seen.add(hh); skills += 1
                o = os.path.join(out, os.path.relpath(p, src)); os.makedirs(os.path.dirname(o), exist_ok=True); shutil.copy(p, o); n += 1
        if not skills: shutil.rmtree(out, ignore_errors=True); return {"repo": repo, "skipped": "no SKILL.md files", "licence": lic}
        shutil.copy(os.path.join(src, lf[0]), out + "/LICENSE"); c = subprocess.run(["git", "-C", src, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        open(out + "/SOURCE.txt", "w").write("https://github.com/%s\ncommit %s\nlicence %s (LICENSE file read)\n.md only, no scripts, filtered by skill_ingest.py; third-party data, never run\n" % (repo, c, lic))
        return {"repo": repo, "licence": lic, "skills": skills, "md_files": n, "skipped_files": sk, "duplicates": dup}
    except Exception as e: return {"repo": repo, "skipped": "error %s" % type(e).__name__}
    finally: shutil.rmtree(tmp, ignore_errors=True)
if __name__ == "__main__":
    seen = hashes(); before = len(seen)
    with cf.ThreadPoolExecutor(4) as ex: R = list(ex.map(lambda r: one(r, seen), sys.argv[1:]))
    for r in R: print(json.dumps(r))
    print(json.dumps({"skill_md_before": before, "skill_md_after": len(seen), "added": len(seen) - before}))
