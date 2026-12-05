#!/usr/bin/env python3
"""Science/universe stream: pulls REAL free sources (arXiv API, NASA APOD via DEMO_KEY, ESA RSS) into
roles/knowledge/science-universe.md, dated and cited. Zero model calls - entries are source excerpts, never invented facts.
Run by the worker loop, time-gated (STAMP, every 6h)."""
import json, os, re, time, urllib.request, xml.etree.ElementTree as ET
APP = os.environ.get("AGENCY_APP", "/app"); WEB = os.environ.get("AGENCY_WEB", "/srv/web")
OUT = os.path.join(APP, "roles", "knowledge", "science-universe.md")
STAMP = os.path.join(WEB, ".science_stream_ts")
GAP = 6 * 3600
UA = {"User-Agent": "spx-agency-science-stream/1.0 (educational)"}
def get(url, timeout=20):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()
def arxiv():
    x = ET.fromstring(get("http://export.arxiv.org/api/query?search_query=cat:astro-ph.CO+OR+cat:astro-ph.EP&sortBy=submittedDate&sortOrder=descending&max_results=3"))
    ns = {"a": "http://www.w3.org/2005/Atom"}; out = []
    for e in x.findall("a:entry", ns):
        title = " ".join(e.find("a:title", ns).text.split())
        link = e.find("a:id", ns).text.strip()
        summ = " ".join(e.find("a:summary", ns).text.split())[:350]
        out.append(("arXiv astro-ph", title, link, summ))
    return out
def nasa_apod():
    d = json.loads(get("https://api.nasa.gov/planetary/apod?api_key=DEMO_KEY"))
    return [("NASA APOD", d.get("title", "?"), d.get("url") or d.get("hdurl", ""), d.get("explanation", "")[:350])]
def esa():
    x = ET.fromstring(get("https://esahubble.org/rss/feed.xml"))
    out = []
    for i in x.findall(".//item")[:2]:
        out.append(("ESA/Hubble (NASA-ESA-CSA)", i.findtext("title", "?").strip(), i.findtext("link", "").strip(), re.sub(r"<[^>]+>", "", i.findtext("description", ""))[:350].strip()))
    return out
def nasa_news():
    x = ET.fromstring(get("https://www.nasa.gov/rss/dyn/breaking_news.rss"))
    out = []
    for i in x.findall(".//item")[:2]:
        out.append(("NASA news", i.findtext("title", "?").strip(), i.findtext("link", "").strip(), re.sub(r"<[^>]+>", "", i.findtext("description", ""))[:350].strip()))
    return out
def run(force=False):
    if not force and os.path.exists(STAMP) and time.time() - os.path.getmtime(STAMP) < GAP: return "fresh, skipped"
    entries = []
    for f in (arxiv, nasa_apod, nasa_news, esa):
        try: entries += f()
        except Exception as e: print("science_stream: %s failed: %s" % (f.__name__, str(e)[:120]), flush=True)
    if not entries: return "all sources failed"
    today = time.strftime("%Y-%m-%d")
    md = ["\n## %s (fetched, cited; excerpts from source, not model-written)\n" % today]
    for src, title, link, summ in entries:
        md.append("- **%s** [%s](%s)\n  %s..." % (src, title, link, summ))
    hdr = "# Science / universe stream\n\nReal fetched sources only: arXiv (astro-ph), NASA APOD, ESA Space Science. Every entry is dated and linked. Excerpts are from the source, UNVERIFIED by us.\n"
    old = open(OUT).read() if os.path.exists(OUT) else hdr
    if not old.startswith("# Science"): old = hdr + old
    open(OUT, "w").write(old.rstrip() + "\n" + "\n".join(md) + "\n")
    open(STAMP, "w").write(str(time.time()))
    return "%d entries added" % len(entries)
if __name__ == "__main__":
    print(run(force=True))
