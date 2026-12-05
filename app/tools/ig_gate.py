#!/usr/bin/env python3
"""Instagram gate for the agency. Enforces ig_policy.json before any post or follow.
Commands:
  check | record --type post_photo|post_reel [--note T]
  follow-check | follow-record --target @handle | follow-plan [--date YYYY-MM-DD]
  follow-halt --reason TEXT | follow-resume
Exit 0 = allowed/ok, exit 3 = blocked by policy. No credentials here."""
import json, sys, os, fcntl, time, argparse, random, datetime

SC = "/tmp/sc"
POLICY = os.path.join(SC, "ig_policy.json")
POSTS = os.path.join(SC, "ig_posts.json")
FOLLOWS = os.path.join(SC, "ig_follows.json")
LOCK = os.path.join(SC, ".lock")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

def load(p, d):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return d

def save_atomic(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w") as f: json.dump(obj, f, indent=1)
    os.replace(tmp, p)

def ramp_cap(pol, day):
    fr = pol.get("follow_ramp", {})
    if not fr.get("enabled") or fr.get("halt") or not fr.get("start_date"): return 0
    if fr.get("cap_override"): return int(fr["cap_override"])
    sd = datetime.date.fromisoformat(fr["start_date"])
    n = (day - sd).days
    if n < 0: return 0
    return min(int(fr.get("max_per_day", 100)), int(fr.get("start_per_day", 30)) + n * int(fr.get("step_per_clean_day", 10)))

def day_bounds_ist(pol, day):
    fr = pol.get("follow_ramp", {})
    hs, ms = map(int, fr.get("window_start_ist", "09:00").split(":"))
    he, me = map(int, fr.get("window_end_ist", "23:00").split(":"))
    d0 = datetime.datetime.combine(day, datetime.time(hs, ms), IST)
    d1 = datetime.datetime.combine(day, datetime.time(he, me), IST)
    return d0.timestamp(), d1.timestamp()

def follow_plan(pol, day):
    cap = ramp_cap(pol, day)
    if cap <= 0: return []
    t0, t1 = day_bounds_ist(pol, day)
    avg = (t1 - t0) / cap
    gmin = max(float(pol["follow_ramp"].get("min_gap_floor_min", 5)) * 60, avg * 0.55)
    gmax = avg * 1.6
    rng = random.Random("ig-" + day.isoformat())
    slots = []
    for shrink in (1.0, 0.85, 0.7):
        slots, t = [], t0 + rng.uniform(0, avg * 0.4)
        while len(slots) < cap and t < t1:
            slots.append(t)
            t += rng.uniform(gmin * shrink, gmax * shrink)
        if len(slots) >= cap: break
    return slots

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["check", "record", "follow-check", "follow-record", "follow-plan", "follow-halt", "follow-resume"])
    ap.add_argument("--type", default="post_photo")
    ap.add_argument("--note", default="")
    ap.add_argument("--target", default="")
    ap.add_argument("--reason", default="")
    ap.add_argument("--date", default="")
    a = ap.parse_args()
    pol = load(POLICY, {})
    now = time.time()
    today = datetime.datetime.now(IST).date()
    day = datetime.date.fromisoformat(a.date) if a.date else today
    with open(LOCK, "w") as lf:
        fcntl.flock(lf, fcntl.LOCK_EX)
        if a.cmd in ("check", "record"):
            maxd = int(pol.get("max_posts_per_day", 2)); gap = float(pol.get("min_gap_hours", 6)) * 3600
            data = load(POSTS, {"posts": []})
            posts = [p for p in data.get("posts", []) if now - p.get("ts", 0) < 86400]
            data["posts"] = posts
            if a.cmd == "record" and a.type not in set(pol.get("allowed_actions", [])):
                print(json.dumps({"recorded": False, "reason": "action type not allowed"})); sys.exit(3)
            last = max((p.get("ts", 0) for p in posts), default=0)
            reasons = []
            if len(posts) >= maxd: reasons.append(f"daily cap reached ({len(posts)}/{maxd})")
            if now - last < gap: reasons.append(f"min gap not met ({int((now-last)/60)} min ago, need {int(gap/60)})")
            if a.cmd == "check":
                print(json.dumps({"allowed": not reasons, "posts_last_24h": len(posts), "cap": maxd, "reasons": reasons}))
                sys.exit(0 if not reasons else 3)
            if reasons:
                print(json.dumps({"recorded": False, "reasons": reasons})); sys.exit(3)
            posts.append({"ts": now, "type": a.type, "note": a.note[:200]})
            save_atomic(POSTS, data)
            print(json.dumps({"recorded": True, "posts_last_24h": len(posts), "cap": maxd})); return
        # follow commands
        if a.cmd == "follow-halt":
            pol.setdefault("follow_ramp", {})["halt"] = True
            pol["follow_ramp"]["halt_reason"] = a.reason or "manual halt"
            save_atomic(POLICY, pol)
            print(json.dumps({"halt": True, "reason": pol["follow_ramp"]["halt_reason"]})); return
        if a.cmd == "follow-resume":
            pol.setdefault("follow_ramp", {})["halt"] = False
            pol["follow_ramp"]["halt_reason"] = ""
            save_atomic(POLICY, pol)
            print(json.dumps({"halt": False})); return
        cap = ramp_cap(pol, day)
        t0, t1 = day_bounds_ist(pol, day)
        data = load(FOLLOWS, {"follows": []})
        todays = [f for f in data.get("follows", []) if t0 <= f.get("ts", 0) <= t1]
        if a.cmd == "follow-plan":
            slots = follow_plan(pol, day)
            print(json.dumps({"date": day.isoformat(), "cap": cap, "slots": len(slots),
                "times_ist": [datetime.datetime.fromtimestamp(s, IST).strftime("%H:%M") for s in slots]})); return
        reasons = []
        fr = pol.get("follow_ramp", {})
        if fr.get("halt"): reasons.append("halted: " + (fr.get("halt_reason") or "manual"))
        if not fr.get("start_date"): reasons.append("no start_date (seeds/confirmation pending)")
        elif cap <= 0: reasons.append("follow cap is 0 for this day (before ramp start)")
        if cap and len(todays) >= cap: reasons.append(f"daily follow cap reached ({len(todays)}/{cap})")
        lastf = max((f.get("ts", 0) for f in todays), default=0)
        floor = float(fr.get("min_gap_floor_min", 5)) * 60
        if lastf and now - lastf < floor: reasons.append(f"gap floor: last follow {int((now-lastf)/60)} min ago")
        if not (t0 <= now <= t1): reasons.append("outside follow window (IST)")
        if a.cmd == "follow-check":
            print(json.dumps({"allowed": not reasons, "follows_today": len(todays), "cap_today": cap, "reasons": reasons}))
            sys.exit(0 if not reasons else 3)
        if not a.target:
            print(json.dumps({"recorded": False, "reason": "no --target"})); sys.exit(3)
        if reasons:
            print(json.dumps({"recorded": False, "reasons": reasons})); sys.exit(3)
        todays.append({"ts": now, "target": a.target[:100]})
        data["follows"] = todays
        save_atomic(FOLLOWS, data)
        print(json.dumps({"recorded": True, "target": a.target, "follows_today": len(todays), "cap_today": cap}))

if __name__ == "__main__": main()
