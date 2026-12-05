import json,os,subprocess,sys,time,urllib.request
H=os.path.expanduser("~/models"); R=json.load(open(os.path.join(os.path.dirname(__file__),"registry.json"))); OUT=os.environ.get("BENCH_OUT","/tmp/sc/models_bench.jsonl")
done={json.loads(l)["id"] for l in open(OUT)} if os.path.exists(OUT) else set()
for m in R:
    if m["id"] in done: continue
    rec={"id":m["id"],"repo":m["repo"],"license":m["license"],"ts":time.strftime("%H:%M:%S")}; p=os.path.join(H,m["file"])
    try:
        if not os.path.exists(p):
            t=time.time(); urllib.request.urlretrieve("https://huggingface.co/%s/resolve/main/%s"%(m["repo"],m["file"]),p+".part"); os.rename(p+".part",p); rec["download_s"]=round(time.time()-t,1)
        rec["size_mb"]=round(os.path.getsize(p)/1e6)
        r=subprocess.run([sys.executable,os.path.join(os.path.dirname(__file__),"bench_one.py"),p],capture_output=True,text=True,timeout=300)
        if r.returncode==0: rec.update(json.loads(r.stdout.strip().splitlines()[-1])); rec["status"]="ran"
        else: rec["status"]="failed"; rec["error"]=(r.stderr.strip().splitlines() or ["exit %d (likely out of memory)"%r.returncode])[-1][:200]
    except Exception as e: rec["status"]="failed"; rec["error"]=str(e)[:200]
    open(OUT,"a").write(json.dumps(rec)+"\n")
