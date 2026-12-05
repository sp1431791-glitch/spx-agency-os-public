#!/usr/bin/env python3
"""Full-city map builder from OpenStreetMap (ODbL, attribution baked into the page).
Layers: roads, building footprints, named POIs, place labels, water, waterways, landuse.
Data is chunked into a grid so a phone loads only the visible chunks. Public Overpass API,
identifying User-Agent, max 2 parallel requests, disk cache (repeat builds never re-fetch).
Usage: python3 citymap.py NAME south,west,north,east OUTDIR [grid]
Prints real timings and counts as JSON. Large cities take minutes; countries need a server + PBF."""
import json, os, sys, time, hashlib, urllib.request, urllib.parse, concurrent.futures as cf

UA = "SPX-AgencyResearchBot/0.1 (city demo, read-only)"
CACHE = os.environ.get("MAP_CACHE", os.path.expanduser("~/.cache/spx_osm"))
ROAD_CLS = {'motorway': 0, 'trunk': 0, 'primary': 1, 'secondary': 2, 'tertiary': 3, 'residential': 4, 'unclassified': 4}
QUERIES = {
    "roads": 'way["highway"](%s);out geom;',
    "buildings": 'way["building"](%s);out geom;',
    "water": '(way["natural"="water"](%s);way["waterway"](%s););out geom;',
    "landuse": '(way["landuse"](%s);way["leisure"~"park|garden|playground"](%s););out geom;',
    "pois": '(node["name"]["amenity"](%s);node["name"]["shop"](%s);node["name"]["tourism"](%s);node["name"]["leisure"](%s);node["name"]["office"](%s);node["name"]["craft"](%s);node["name"]["healthcare"](%s););out;',
    "places": 'node["place"]["name"](%s);out;',
}
POI_KEYS = ("amenity", "shop", "tourism", "leisure", "office", "craft", "healthcare")

ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]

def overpass(q, tries=3, timeout=180):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, hashlib.sha1(("city1" + q).encode()).hexdigest() + ".json")
    if os.path.exists(f): return json.load(open(f)), True
    for i in range(tries):
        try:
            ep = ENDPOINTS[i % len(ENDPOINTS)]
            r = urllib.request.urlopen(urllib.request.Request(ep, data=urllib.parse.urlencode({"data": q}).encode(), headers={"User-Agent": UA}), timeout=timeout).read()
            open(f, "wb").write(r); return json.loads(r), False
        except Exception:
            if i == tries - 1: raise
            time.sleep(6 * (i + 1))

def sub_tiles(s, w, n, e, k):
    xs = [w + (e - w) * i / k for i in range(k + 1)]; ys = [s + (n - s) * i / k for i in range(k + 1)]
    return [(round(ys[j], 5), round(xs[i], 5), round(ys[j + 1], 5), round(xs[i + 1], 5)) for j in range(k) for i in range(k)]

def fetch_layer(layer, bbox, tile_k):
    s, w, n, e = bbox
    boxes = sub_tiles(s, w, n, e, tile_k) if tile_k > 1 else [bbox]
    qs = []
    for b in boxes:
        bb = "%s,%s,%s,%s" % b
        q = QUERIES[layer]
        qs.append("[out:json][timeout:170];" + (q % ((bb,) * q.count("%s"))))
    t0 = time.time()
    with cf.ThreadPoolExecutor(2) as ex: res = list(ex.map(overpass, qs))
    els, cached = [], True
    for d, c in res:
        els += d.get("elements", []); cached = cached and c
    return els, round(time.time() - t0, 1), cached

def build(name, s, w, n, e, out, grid=6, progress=None):
    def log(m):
        if progress: progress(m)
    t0 = time.time(); bbox = (s, w, n, e); os.makedirs(out, exist_ok=True)
    # buildings are the heavy layer: tile 3x3; roads 2x2; the rest in one query
    plan = [("buildings", 3), ("roads", 2), ("water", 1), ("landuse", 1), ("pois", 1), ("places", 1)]
    layers, stats = {}, {}
    for layer, tk in plan:
        els, sec, cached = fetch_layer(layer, bbox, tk)
        layers[layer] = els; stats[layer] = {"elements": len(els), "fetch_s": sec, "from_cache": cached}
        log("layer %s: %d elements in %.1fs (cache %s)" % (layer, len(els), sec, cached))
    t1 = time.time()
    # chunk grid over the bbox
    def cell(lon, lat):
        i = min(grid - 1, max(0, int((lon - w) / (e - w) * grid))); j = min(grid - 1, max(0, int((lat - s) / (n - s) * grid)))
        return j * grid + i
    chunks = {}
    def put(lon, lat, layer, item):
        c = chunks.setdefault(cell(lon, lat), {"roads": [], "buildings": [], "water": [], "landuse": []})
        c[layer].append(item)
    seen = set(); n_roads = n_bld = n_water = n_land = 0
    for el in layers["roads"]:
        if el["type"] != "way" or "geometry" not in el or el["id"] in seen: continue
        seen.add(el["id"]); h = el["tags"].get("highway", ""); c = ROAD_CLS.get(h, 5 if h in ("service", "living_street", "track", "road", "footway", "path", "cycleway", "steps") else 6)
        g = [[round(p["lon"], 5), round(p["lat"], 5)] for p in el["geometry"]]
        nm = el["tags"].get("name", "")
        cells = {cell(lon, lat) for lon, lat in g[::max(1, len(g) // 6)]}
        for ci in cells: chunks.setdefault(ci, {"roads": [], "buildings": [], "water": [], "landuse": []})["roads"].append({"c": c, "n": nm, "g": g})
        n_roads += 1
    seen = set()
    for el in layers["buildings"]:
        if el["type"] != "way" or "geometry" not in el or el["id"] in seen: continue
        seen.add(el["id"])
        g = [[round(p["lon"], 5), round(p["lat"], 5)] for p in el["geometry"]]
        cells = {cell(lon, lat) for lon, lat in g[::max(1, len(g) // 4)]}
        for ci in cells: chunks.setdefault(ci, {"roads": [], "buildings": [], "water": [], "landuse": []})["buildings"].append(g)
        n_bld += 1
    seen = set()
    for layer, key in (("water", "water"), ("landuse", "landuse")):
        for el in layers[layer]:
            if el["type"] != "way" or "geometry" not in el or el["id"] in seen and layer == "water": continue
            g = [[round(p["lon"], 5), round(p["lat"], 5)] for p in el["geometry"]]
            kind = el["tags"].get("natural") or el["tags"].get("waterway") or el["tags"].get("landuse") or el["tags"].get("leisure") or ""
            cells = {cell(lon, lat) for lon, lat in g[::max(1, len(g) // 4)]}
            for ci in cells: chunks.setdefault(ci, {"roads": [], "buildings": [], "water": [], "landuse": []})[layer].append({"k": kind, "g": g})
            if layer == "water": n_water += 1
            else: n_land += 1
    pois, names = [], []
    seen = set()
    for el in layers["pois"]:
        if el["id"] in seen: continue
        seen.add(el["id"]); t = el.get("tags", {}); kind = next((t[k] for k in POI_KEYS if k in t), "poi")
        pois.append({"n": t.get("name", ""), "k": kind, "g": [round(el["lon"], 5), round(el["lat"], 5)]})
        names.append([t.get("name", ""), round(el["lat"], 5), round(el["lon"], 5), kind])
    places = []
    for el in layers["places"]:
        t = el.get("tags", {}); places.append({"n": t.get("name", ""), "k": t.get("place", ""), "g": [round(el["lon"], 5), round(el["lat"], 5)]})
        names.append([t.get("name", ""), round(el["lat"], 5), round(el["lon"], 5), "place:" + t.get("place", "")])
    for wway in layers["roads"]:
        nm = wway.get("tags", {}).get("name")
        if nm and "geometry" in wway:
            m = wway["geometry"][len(wway["geometry"]) // 2]; names.append([nm, round(m["lat"], 5), round(m["lon"], 5), "road"])
    # write chunk files
    cdir = os.path.join(out, "chunks"); os.makedirs(cdir, exist_ok=True)
    sizes = []
    for ci, c in chunks.items():
        p = os.path.join(cdir, "%d.json" % ci)
        json.dump(c, open(p, "w"), separators=(",", ":")); sizes.append(os.path.getsize(p))
    json.dump(pois, open(os.path.join(out, "pois.json"), "w"), separators=(",", ":"))
    json.dump(places, open(os.path.join(out, "places.json"), "w"), separators=(",", ":"))
    json.dump(sorted({tuple(n) for n in names}), open(os.path.join(out, "names.json"), "w"), separators=(",", ":"))
    idx = {"name": name, "bbox": [s, w, n, e], "grid": grid, "chunks": sorted(chunks.keys()),
           "attribution": "\u00a9 OpenStreetMap contributors, ODbL 1.0"}
    json.dump(idx, open(os.path.join(out, "index.json"), "w"), separators=(",", ":"))
    tpl = open(os.path.join(os.path.dirname(__file__), "city_template.html")).read()
    open(os.path.join(out, "map.html"), "w").write(tpl)
    t2 = time.time()
    total_bytes = sum(sizes) + os.path.getsize(os.path.join(out, "pois.json")) + os.path.getsize(os.path.join(out, "places.json")) + os.path.getsize(os.path.join(out, "names.json"))
    return {"name": name, "roads": n_roads, "buildings": n_bld, "water": n_water, "landuse": n_land,
            "pois": len(pois), "places": len(places), "names": len(names), "chunks": len(chunks),
            "chunk_bytes_max": max(sizes) if sizes else 0, "total_bytes": total_bytes,
            "fetch_s": round(t1 - t0, 1), "convert_write_s": round(t2 - t1, 1), "total_s": round(t2 - t0, 1),
            "layers": stats}

if __name__ == "__main__":
    s, w, n, e = map(float, sys.argv[2].split(","))
    g = int(sys.argv[4]) if len(sys.argv) > 4 else 6
    print(json.dumps(build(sys.argv[1], s, w, n, e, sys.argv[3], g, progress=lambda m: print(m, file=sys.stderr))))
