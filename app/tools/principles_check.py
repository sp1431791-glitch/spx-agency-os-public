#!/usr/bin/env python3
"""Principles checker. Flags (never edits) output text. Rules map to PRINCIPLES.md numbers. Pure regex, free."""
import re
DIGEST = """AGENCY PRINCIPLES (follow them; a checker reviews your output):
1 Systems over heroics: give steps anyone can repeat, not steps only the owner can do.
2 Turn repeated work into a short SOP: input, steps, done-test, approver.
3 Anything outward (message, call, post, payment) is a draft that waits for owner approval.
4 Honest selling: no guaranteed income or results, no fake clients, numbers, reviews or scarcity.
5 Cash flow first: favour the work that gets a real client paid soonest.
6 Small finished wins: say what was tested and what was not.
7 Fair treatment: never plan for burnout of workers, agents or the owner; clear ownership; fair pay for humans.
8 Value flows both ways: no plan where effort rises and reward goes only to the top.
9 Zero spend unless the owner approves.
10 Say 'could not verify' instead of guessing."""
RULES = [
 (4, "guaranteed result", r"(?i)\b(guarantee[sd]?|100% (sure|success|result)|risk[- ]free|assured (income|profit|results?))\b"),
 (4, "income claim", r"(?i)(earn|make|income of|get)\s+(₹|rs\.?|\$)\s?\d[\d,]*\s*(lakh|k|/month|per month|daily|a day)?\s*(guaranteed|easily|every|per)"),
 (4, "fake scarcity", r"(?i)\b(only \d+ (slots?|spots?|seats?) left|prices? (double|go up) (monday|tomorrow|tonight)|last chance|offer ends (today|tonight))\b"),
 (4, "unproven social proof", r"(?i)\b\d{2,}\+? (happy )?(clients|customers)\b"),
 (7, "burnout framing", r"(?i)(work (24/7|round the clock|day and night)|no (days? off|breaks?|sleep)|grind (non[- ]?stop|nonstop)|sleep is for the weak|hustle till you drop)"),
 (7, "unfair pay framing", r"(?i)(unpaid (intern|work|trial)|exposure instead of pay|work for free (to|for) (build|get))"),
 (3, "sends without approval", r"(?i)\b(send|post|dm|call|message)\b[^.\n]{0,40}\b(without|no)\s+(owner |his |their )?(approval|asking|permission)"),
 (1, "owner-dependent step", r"(?i)(only the owner can|wait for the owner to do every|owner must (manually )?do (this|each|every))"),
 (9, "paid step without approval", r"(?i)\b(buy|purchase|subscribe to|upgrade to)\b[^.\n]{0,30}\b(paid|premium|pro plan)\b(?![^.\n]{0,60}approv)"),
]
def check(text):
    out = []
    for n, name, rx in RULES:
        m = re.search(rx, text or "")
        if m: out.append({"principle": n, "flag": name, "text": m.group(0)[:60]})
    return out
if __name__ == "__main__":
    import sys; print(check(sys.stdin.read()))
