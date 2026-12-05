#!/bin/bash
# Free local pre-push gate. Run on demand: app/tools/prepush_gate.sh   Exit 1 blocks a push.
cd "$(dirname "$0")/../.." || exit 1
FAIL=0; say(){ echo "[$1] $2"; }
SRC=$(find app tests deploy *.sh -type f \( -name '*.py' -o -name '*.sh' -o -name '*.js' -o -name '*.html' -o -name '*.json' -o -name '*.md' -o -name '*.yml' -o -name '.env*' \) 2>/dev/null | grep -vE '/(skills|archive|knowledge|outputs|recovered)/|\.bak|tasks.*\.json|learning.jsonl')
# Gate 1: secrets
PAT='(hf_[A-Za-z0-9]{20,}|[0-9]{8,10}:AA[A-Za-z0-9_-]{30,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY|(password|passwd|secret|api_?key|token)["'"'"' ]*[:=]["'"'"' ]*[A-Za-z0-9_\-]{16,}["'"'"'])'
H=$(echo "$SRC" | xargs grep -InE "$PAT" 2>/dev/null | grep -v 'environ\|getenv\|_FILE\|template' | head -20)
if [ -n "$H" ]; then say FAIL "possible secrets:"; echo "$H" | cut -c1-120 | sed -E 's/(:)[^:]{30,}$/\1[cut]/'; FAIL=1; else say PASS "secret scan (patterns for HF, Telegram, OpenAI-style, AWS, GitHub, private keys, inline passwords)"; fi
# Gate 2: security grep
V=$(echo "$SRC" | grep '\.py$' | xargs grep -nE 'shell=True|os\.system\(|eval\(|exec\(|pickle\.load|yaml\.load\(' 2>/dev/null | head)
[ -n "$V" ] && { say FAIL "dangerous calls:"; echo "$V"; FAIL=1; } || say PASS "no shell=True / os.system / eval / exec / pickle"
S=$(echo "$SRC" | grep '\.py$' | xargs grep -nE 'execute\((f"|f'"'"')|execute\([^)]*\.format\(' 2>/dev/null | head)
[ -n "$S" ] && { say FAIL "SQL built from strings:"; echo "$S"; FAIL=1; } || say PASS "SQL uses parameters (f-string/.format inside execute is blocked; taskdb's % use only joins '?' placeholders)"
B=$(echo "$SRC" | grep '\.py$' | xargs grep -nE '"0\.0\.0\.0"|bind[ =]+0\.0\.0\.0' 2>/dev/null | head)
[ -n "$B" ] && { say FAIL "binds all interfaces:"; echo "$B"; FAIL=1; } || say PASS "no server binds 0.0.0.0"
C=$(echo "$SRC" | grep '\.py$' | xargs grep -nE 'Allow-Origin["'"'"', ]+\*' 2>/dev/null | head)
[ -n "$C" ] && { say FAIL "wildcard CORS:"; echo "$C"; FAIL=1; } || say PASS "no wildcard CORS"
# Gate 3: syntax + tests
for f in $(echo "$SRC" | grep '\.py$'); do python3 -m py_compile "$f" 2>/dev/null || { say FAIL "syntax: $f"; FAIL=1; }; done; say PASS "python syntax checked"
for f in $(echo "$SRC" | grep '\.sh$'); do bash -n "$f" || { say FAIL "shell syntax: $f"; FAIL=1; }; done
if [ -f tests/selftest.py ]; then T=$(AGENCY_APP=$PWD/app AGENCY_WEB=/tmp/sc timeout 250 python3 tests/selftest.py 2>&1 | tail -3); echo "$T" | grep -q "ALL PASS" && say PASS "selftest ALL PASS" || { say FAIL "selftest: $T"; FAIL=1; }; fi
[ $FAIL = 0 ] && echo "GATE: OK to push" || echo "GATE: BLOCKED"; exit $FAIL
