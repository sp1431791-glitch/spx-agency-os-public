import sys,json,time,resource
path=sys.argv[1]; from llama_cpp import Llama
t0=time.time(); m=Llama(model_path=path,n_ctx=1024,n_threads=1,verbose=False); load=time.time()-t0; out={"load_s":round(load,1)}
for name,pr in (("chat","Explain in 3 short sentences why a small shop needs a website."),("code","Write a Python function that returns the n-th Fibonacci number.")):
    t=time.time(); n=0; first=None
    for ch in m.create_chat_completion(messages=[{"role":"user","content":pr}],max_tokens=48,stream=True):
        if ch["choices"][0]["delta"].get("content"):
            n+=1
            if first is None: first=time.time()-t
    dt=time.time()-t; out[name]={"tokens":n,"first_token_s":round(first or 0,2),"tok_per_s":round(n/(dt-(first or 0)+1e-9),2) if n>1 else 0}
out["peak_rss_mb"]=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
print(json.dumps(out))
