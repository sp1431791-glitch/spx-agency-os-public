#!/usr/bin/env python3
"""assign.py add ROLE_ID "title" | done TASK_ID "lesson"  -> updates tasks.json, roster_state.json, learning.jsonl (real entries only)."""
import json,sys,time,os
d=os.path.dirname(os.path.abspath(__file__));T=d+"/tasks.json";R=d+"/roster.json"
t=json.load(open(T));ros={r["id"]:r for r in json.load(open(R))["roster"]}
def save():
    json.dump(t,open(T,"w"),indent=1)
    st={}
    for k in t["tasks"]:
        if k["status"]=="doing": st[k["role"]]={"state":"active","detail":k["title"]}
    json.dump({"generated_at":time.strftime("%Y-%m-%d %H:%M:%S"),"roles":st},open(d+"/roster_state.json","w"),indent=1)
a=sys.argv
if a[1]=="add":
    assert a[2] in ros,"unknown role";i=len(t["tasks"])+1
    t["tasks"].append({"id":i,"role":a[2],"title":a[3],"status":"doing","started":time.strftime("%Y-%m-%d %H:%M:%S")});save();print("task",i)
elif a[1]=="done":
    k=[x for x in t["tasks"] if x["id"]==int(a[2])][0];k["status"]="done";k["finished"]=time.strftime("%Y-%m-%d %H:%M:%S");save()
    if len(a)>3: open(d+"/learning.jsonl","a").write(json.dumps({"ts":k["finished"],"role":k["role"],"task":k["title"],"lesson":a[3]})+"\n")
