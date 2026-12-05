#!/usr/bin/env python3
"""news_stream.py - world news layer for map v2.
Zero-budget: GDELT GEO 2.0 API (geolocated, primary) with long backoff on 429,
Google News RSS fallback (no geo; a tiny built-in gazetteer places major-city
headlines approximately, the rest go in an unlocated list).
Writes app/web/news.json. Stdlib only. No model calls."""
import json, os, re, time, urllib.request, urllib.error, xml.etree.ElementTree as ET

ROOT = os.path.expanduser("~/agency_deploy/app")
OUT = os.path.join(ROOT, "web", "news.json")
UA = {"User-Agent": "spx-agency-news/1.0 (personal dashboard; stdlib urllib)"}
GDELT = ("https://api.gdeltproject.org/api/v2/geo/geo?query=world&format=geojson"
         "&mode=PointData&maxrows=75&timespan=24h")
GNEWS = "https://news.google.com/rss/search?q=world&hl=en-IN&gl=IN&ceid=IN:en"

# Tiny gazetteer: name -> (lat, lon). Only used on RSS titles; marked approximate.
GAZ = {
 "delhi": (28.61,77.21), "new delhi": (28.61,77.21), "mumbai": (19.08,72.88),
 "india": (26.85,80.95), "kolkata": (22.57,88.36), "chennai": (13.08,80.27),
 "bengaluru": (12.97,77.59), "bangalore": (12.97,77.59), "hyderabad": (17.38,78.49),
 "london": (51.51,-0.13), "paris": (48.86,2.35), "berlin": (52.52,13.40),
 "kyiv": (50.45,30.52), "kiev": (50.45,30.52), "moscow": (55.76,37.62),
 "washington": (38.90,-77.04), "new york": (40.71,-74.01), "los angeles": (34.05,-118.24),
 "beijing": (39.90,116.40), "shanghai": (31.23,121.47), "tokyo": (35.68,139.69),
 "seoul": (37.57,126.98), "pyongyang": (39.03,125.75), "taipei": (25.03,121.57),
 "dubai": (25.20,55.27), "riyadh": (24.71,46.68), "tehran": (35.69,51.39),
 "tel aviv": (32.09,34.78), "gaza": (31.50,34.47), "jerusalem": (31.77,35.21),
 "baghdad": (33.31,44.36), "ankara": (39.93,32.86), "istanbul": (41.01,28.98),
 "cairo": (30.04,31.24), "nairobi": (-1.29,36.82), "lagos": (6.52,3.38),
 "johannesburg": (-26.20,28.05), "sydney": (-33.87,151.21), "auckland": (-36.85,174.76),
 "singapore": (1.35,103.82), "hong kong": (22.32,114.17), "bangkok": (13.76,100.50),
 "jakarta": (-6.21,106.85), "manila": (14.60,120.98), "hanoi": (21.03,105.85),
 "islamabad": (33.69,73.06), "karachi": (24.86,67.00), "kabul": (34.53,69.17),
 "dhaka": (23.81,90.41), "colombo": (6.93,79.86), "kathmandu": (27.72,85.32),
 "brasilia": (-15.79,-47.88), "sao paulo": (-23.55,-46.63), "buenos aires": (-34.60,-58.38),
 "mexico city": (19.43,-99.13), "ottawa": (45.42,-75.70), "toronto": (43.65,-79.38),
 "rome": (41.90,12.50), "madrid": (40.42,-3.70), "amsterdam": (52.37,4.90),
 "brussels": (50.85,4.35), "vienna": (48.21,16.37), "warsaw": (52.23,21.01),
 "stockholm": (59.33,18.07), "oslo": (59.91,10.75), "athens": (37.98,23.73),
 "abuja": (9.06,7.49), "addis ababa": (9.01,38.75), "khartoum": (15.50,32.53),
 "riyadh": (24.71,46.68), "doha": (25.29,51.53), "canberra": (-35.28,149.13),
}

def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()

def from_gdelt():
    raw = fetch(GDELT)
    gj = json.loads(raw)
    feats = (gj or {}).get("features") or []
    out = []
    for f in feats:
        try:
            p = f.get("properties") or {}
            coords = (f.get("geometry") or {}).get("coordinates") or []
            name = (p.get("name") or "").strip()
            url = (p.get("url") or "").strip()
            if len(coords) >= 2 and name and url:
                out.append({"title": name, "url": url, "lat": coords[1],
                            "lon": coords[0], "approx": False})
        except Exception:
            continue
    return out[:75]

def from_gnews():
    raw = fetch(GNEWS)
    root = ET.fromstring(raw)
    located, unlocated = [], []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        low = " " + title.lower() + " "
        hit = None
        for name, (la, lo) in GAZ.items():
            if re.search(r"\b" + re.escape(name) + r"\b", low):
                hit = (la, lo); break
        if hit:
            located.append({"title": title, "url": link, "lat": hit[0],
                            "lon": hit[1], "approx": True})
        else:
            unlocated.append({"title": title, "url": link})
        if len(located) >= 40 and len(unlocated) >= 30:
            break
    return located, unlocated

def main():
    items, unlocated, source = [], [], "none"
    try:
        items = from_gdelt()
        if items:
            source = "gdelt"
    except urllib.error.HTTPError as e:
        if e.code == 429:
            source = "gdelt-429"
    except Exception:
        source = "gdelt-error"
    if not items:
        try:
            items, unlocated = from_gnews()
            if items or unlocated:
                source = ("gnews" if source == "none" else source + "+gnews")
        except Exception:
            pass
    payload = {"ok": bool(items or unlocated), "source": source,
               "updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "items": items, "unlocated": unlocated[:30]}
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(payload, f, separators=(",", ":"))
    os.replace(tmp, OUT)
    sc = "/tmp/sc/news.json"
    if os.path.isdir("/tmp/sc"):
        with open(sc + ".tmp", "w") as f:
            json.dump(payload, f, separators=(",", ":"))
        os.replace(sc + ".tmp", sc)
    print("news:", source, "located=%d unlocated=%d" % (len(items), len(unlocated)))

if __name__ == "__main__":
    main()

STAMP = os.path.join(ROOT, "bridge", ".news_stream_stamp")
GAP = 30 * 60  # 30 minutes
def run(force=False):
    if not force and os.path.exists(STAMP) and time.time() - os.path.getmtime(STAMP) < GAP:
        return "fresh, skipped"
    main()
    open(STAMP, "w").write(str(time.time()))
    return "news.json refreshed"
