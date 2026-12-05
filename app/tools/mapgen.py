#!/usr/bin/env python3
"""Fast road-map builder from OpenStreetMap (ODbL, attribution baked into the page). Public Overpass API, identifying User-Agent, max 2 parallel requests,
disk cache (a repeat build of the same area never touches the network). Small areas only (bbox up to ~0.3 x 0.3 degrees); whole countries need a server + PBF extract.
Usage: python3 mapgen.py NAME south,west,north,east OUTDIR   -> OUTDIR/map.html + roads.json, prints timings as JSON."""
import json, os, sys, time, hashlib, urllib.request, urllib.parse, concurrent.futures as cf
UA = "SPX-AgencyResearchBot/0.1 (small demo, read-only)"; CACHE = os.environ.get("MAP_CACHE", os.path.expanduser("~/.cache/spx_osm"))
CLS = {'motorway': 0, 'trunk': 0, 'primary': 1, 'secondary': 2, 'tertiary': 3, 'residential': 4, 'unclassified': 4}
def fetch(b):
    os.makedirs(CACHE, exist_ok=True); f = os.path.join(CACHE, hashlib.sha1(("v1%s" % (b,)).encode()).hexdigest() + ".json")
    if os.path.exists(f): return json.load(open(f)), True
    q = '[out:json][timeout:90];way["highway"](%s,%s,%s,%s);out geom;' % b
    for i in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": UA}), timeout=120).read()
            open(f, "wb").write(r); return json.loads(r), False
        except Exception as e:
            if i == 2: raise
            time.sleep(5 * (i + 1))
def tiles(s, w, n, e, k=int(os.environ.get("MAP_TILES", "1"))):
    ys = [s + (n - s) * i / k for i in range(k + 1)]; return [(round(ys[i], 5), w, round(ys[i + 1], 5), e) for i in range(k)]
def build(name, s, w, n, e, out):
    t0 = time.time(); T = tiles(s, w, n, e)
    with cf.ThreadPoolExecutor(max(1, min(2, len(T)))) as ex: res = list(ex.map(fetch, T))
    t1 = time.time(); seen = set(); ways = []
    for d, _ in res:
        for el in d["elements"]:
            if el["type"] != "way" or "geometry" not in el or el["id"] in seen: continue
            seen.add(el["id"]); h = el["tags"].get("highway", ""); c = CLS.get(h, 5 if h in ('service', 'living_street', 'track', 'road') else 6)
            ways.append({"c": c, "n": el["tags"].get("name", ""), "g": [[round(p["lon"], 5), round(p["lat"], 5)] for p in el["geometry"]]})
    os.makedirs(out, exist_ok=True); cx, cy = (w + e) / 2, (s + n) / 2
    json.dump({"attribution": "© OpenStreetMap contributors, ODbL 1.0", "ways": ways}, open(out + "/lko_roads.json", "w"), separators=(",", ":"))
    h = open(os.path.join(os.path.dirname(__file__), "map_template.html")).read().replace("80.94", repr(cx)).replace("26.85", repr(cy)).replace("India road map (OSM demo)", name + " road map (OSM)")
    open(out + "/map.html", "w").write(h); t2 = time.time()
    return {"name": name, "ways": len(ways), "fetch_s": round(t1 - t0, 2), "convert_write_s": round(t2 - t1, 2), "total_s": round(t2 - t0, 2), "from_cache": all(c for _, c in res), "bytes": os.path.getsize(out + "/lko_roads.json")}
if __name__ == "__main__":
    s, w, n, e = map(float, sys.argv[2].split(",")); print(json.dumps(build(sys.argv[1], s, w, n, e, sys.argv[3])))
