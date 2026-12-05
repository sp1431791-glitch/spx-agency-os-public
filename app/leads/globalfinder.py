#!/usr/bin/env python3
"""Global lead finder -> crm.db. Sources (public, low-volume, attributed): HN monthly "Seeking Freelancer" thread (Algolia public API), Remotive public jobs API.
Stores: company/hint, country, language guess, source URL, date. Does NOT extract/store personal emails or contact anyone."""
import json,sqlite3,os,re,subprocess,datetime,sys
DB=os.environ.get("AGENCY_DATA","/data")+"/crm.db"
def db():
    c=sqlite3.connect(DB);c.executescript("""CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY,src_id TEXT UNIQUE,name TEXT,need TEXT,country TEXT,lang TEXT,source TEXT,source_url TEXT,found_on TEXT,
stage TEXT DEFAULT 'found',channel_ok TEXT DEFAULT 'none',consent TEXT DEFAULT 'none');
CREATE TABLE IF NOT EXISTS events(ts TEXT,lead_id INTEGER,what TEXT);""");return c
def get(u):
    r=subprocess.run(["curl","-s","-m","40","-A","spx-agency-research/0.1",u],capture_output=True,text=True);return json.loads(r.stdout)
LANG={"United States":"en","USA":"en","Canada":"en","United Kingdom":"en","UK":"en","Germany":"de","Japan":"ja","India":"en","France":"fr","Spain":"es","Brazil":"pt"}
def hn(c,today):
    """latest 'Ask HN: Who is hiring?' thread; keeps only posts that mention freelance/contract/agency work (public posts, source URL kept)"""
    hits=get("https://hn.algolia.com/api/v1/search_by_date?query=%22Who%20is%20hiring%22&tags=story,author_whoishiring&hitsPerPage=5")["hits"]
    t=[h for h in hits if h["title"].startswith("Ask HN: Who is hiring")]
    if not t:return 0
    sid=t[0]["objectID"];n=0
    items=get("https://hn.algolia.com/api/v1/items/%s"%sid)["children"]
    for it in items:
        txt=re.sub("<[^>]+>"," ",it.get("text") or "")
        txt=re.sub(r"&#x2F;","/",txt)
        if not re.search(r"freelanc|contractor|contract basis|agency|outsourc",txt,re.I):continue
        head=txt[:160].strip();cur=c.execute("INSERT OR IGNORE INTO leads(src_id,name,need,country,lang,source,source_url,found_on) VALUES(?,?,?,?,?,?,?,?)",
         ("hn/%s"%it["id"],head[:80],txt[:400],"unknown","en","HN Who is hiring thread (public)","https://news.ycombinator.com/item?id=%s"%it["id"],today));n+=cur.rowcount
    return n
def remotive(c,today):
    n=0
    for j in get("https://remotive.com/api/remote-jobs?category=software-dev&limit=40")["jobs"]:
        loc=j.get("candidate_required_location","");co=next((k for k in LANG if k in loc),"worldwide")
        cur=c.execute("INSERT OR IGNORE INTO leads(src_id,name,need,country,lang,source,source_url,found_on) VALUES(?,?,?,?,?,?,?,?)",
         ("remotive/%s"%j["id"],j["company_name"],j["title"],co,LANG.get(co,"en"),"Remotive (credit required)",j["url"],today));n+=cur.rowcount
    return n
if __name__=="__main__":
    c=db();t=datetime.date.today().isoformat()
    for f in (hn,remotive):
        try:print(f.__name__,f(c,t))
        except Exception as e:print(f.__name__,"error",type(e).__name__,e)
    c.commit()
