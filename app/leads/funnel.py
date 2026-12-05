#!/usr/bin/env python3
"""Real funnel counts from CRM -> funnel.json (dashboard reads it). 0 stays 0."""
import sqlite3,json,os,time
d=os.environ.get("AGENCY_DATA","/data");W=os.environ.get("AGENCY_WEB","/srv/web");
if not os.path.exists(d+"/crm.db"):
    z={"generated_at":time.strftime("%Y-%m-%d %H:%M:%S"),"leads_found":0,"sources":{},"countries":{},"contacts_approved":0,"replies":0,"meetings":0,"paid_clients":0,"note":"no crm.db yet, all zero"}
    json.dump(z,open(W+"/funnel.json","w"),indent=1);print(z);raise SystemExit
c=sqlite3.connect(d+"/crm.db")
q=lambda s:c.execute(s).fetchone()[0]
f={"generated_at":time.strftime("%Y-%m-%d %H:%M:%S"),"leads_found":q("select count(*) from leads"),
"sources":dict(c.execute("select source,count(*) from leads group by 1").fetchall()),"countries":dict(c.execute("select country,count(*) from leads group by 1").fetchall()),
"contacts_approved":q("select count(*) from leads where stage in ('approved','contacted','replied','meeting','won')"),
"replies":q("select count(*) from leads where stage in ('replied','meeting','won')"),
"meetings":q("select count(*) from leads where stage in ('meeting','won')"),"paid_clients":q("select count(*) from leads where stage='won'"),
"note":"target only, no income promise; counts come straight from crm.db"}
json.dump(f,open(W+"/funnel.json","w"),indent=1);print(f)
