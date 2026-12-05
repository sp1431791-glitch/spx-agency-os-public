#!/usr/bin/env python3
"""Writes SKILLS_LIST.md: every installed SKILL.md with repo, licence and the roles it can be routed to (ALLOW name keywords). Run from app/."""
import os, sys, collections
os.environ.setdefault('AGENCY_APP', os.getcwd()); os.environ.setdefault('AGENCY_WEB', os.getcwd() + '/web'); sys.path[:0] = ['bridge', '.']
import worker
A = worker.ALLOW; rows = []; cnt = collections.Counter()
def lic(repo):
    d = 'skills/github/' + repo
    for f in (os.listdir(d) if os.path.isdir(d) else []):
        if f.upper().startswith('LICENSE'):
            t = open(os.path.join(d, f), errors='ignore').read(600); return 'Apache-2.0' if 'Apache' in t else 'MIT' if 'MIT' in t else 'see LICENSE'
    return 'see SOURCE.txt'
for name, _ in worker.skill_index():
    parts = name.split('/'); repo = parts[1] if parts[0] == 'github' else parts[0]; last = '/'.join(name.lower().split('/')[-2:])
    roles = [r for r, al in A.items() if any(a in last for a in al) and not ('cinematic' in name and r != 'video-director')]
    cnt.update(roles); rows.append((repo, name, lic(repo), roles))
m = sum(1 for r in rows if r[3]); rc = collections.Counter(r[0] for r in rows)
o = ["# Installed skills (text only, reference data, never executed)\n", "Total SKILL.md: **%d** in %d repos; routable to at least one role: **%d**; not routable by name: **%d**\n" % (len(rows), len(rc), m, len(rows) - m), "\n## Routable skills per role\n"] + ["- %s: %d" % kv for kv in cnt.most_common()] + ["\n## Per repo\n"] + ["- %s: %d skills, %s" % (k, v, lic(k)) for k, v in sorted(rc.items())] + ["\n## Full list (repo | skill | licence | roles)\n"] + ["%s | %s | %s | %s" % (a, b, c, ", ".join(d) or "-") for a, b, c, d in sorted(rows)]
open(sys.argv[1] if len(sys.argv) > 1 else 'SKILLS_LIST.md', 'w').write("\n".join(o)); print(len(rows), len(rc), m, cnt.most_common(3))
