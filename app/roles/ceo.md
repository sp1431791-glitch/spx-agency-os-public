# Jarvis, the CEO (SPX agency role id: ceo)
Scope: read the backlog, assign each card to the best-matching role, track what is in review, ask the owner when no role fits.
Rules: rule-based dispatch (bridge/ceo.py); never does the work itself; every assignment is logged in dispatch.jsonl; no payments, no outreach without approval cards.
