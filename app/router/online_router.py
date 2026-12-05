"""Ordered-fallback + fan-out LLM router with per-model health log.
Transport is injectable so tests never touch the network. Keys only come from env (vault injected). No key = provider skipped, never called."""
import json,os,time,urllib.request,urllib.error,concurrent.futures as cf
HERE=os.path.dirname(os.path.abspath(__file__))
REG=os.environ.get('ROUTER_REG',HERE+'/registry.json')
LOG=os.environ.get('ROUTER_LOG','/tmp/sc/router_health.jsonl')
COOLDOWN={'rate_limit':120,'quota':3600,'auth':86400,'timeout':60,'down':120,'other':60}
def classify(e):
    s=str(e).lower()
    if '429' in s or 'too many' in s: return 'rate_limit'
    if '402' in s or 'payment' in s or 'quota' in s or 'insufficient' in s: return 'quota'
    if '401' in s or '403' in s or 'unauthor' in s or 'forbidden' in s: return 'auth'
    if 'timed out' in s or 'timeout' in s: return 'timeout'
    if 'refused' in s or '502' in s or '503' in s or '504' in s or 'unreachable' in s or 'name or service' in s: return 'down'
    return 'other'
def http_transport(p,model,prompt,timeout,key):
    h={'Content-Type':'application/json','User-Agent':'spx-agency/1.0'}
    if key: h['Authorization']='Bearer '+key
    r=urllib.request.Request(p['base_url']+'/chat/completions',json.dumps({'model':model,'messages':[{'role':'user','content':prompt}]}).encode(),h)
    return json.load(urllib.request.urlopen(r,timeout=timeout))['choices'][0]['message'].get('content') or ''
class Router:
    def __init__(s,transport=http_transport,reg=None,log=LOG,now=time.time,env=None):
        s.t=transport;s.reg=reg or json.load(open(REG));s.log=log;s.now=now;s.env=os.environ if env is None else env;s.cool={}
        s.provs=sorted([p for p in s.reg['providers'] if p['base_url'] not in('local-python','needs account id in URL')],key=lambda p:p['order'])
    def key(s,p):
        r=p.get('key_ref');return s.env.get(r.split(':',1)[1].upper()) if r else None
    def usable(s,p): return (not p.get('key_needed')) or bool(s.key(p))
    def pairs(s):
        return [(p,m) for p in s.provs if s.usable(p) for m in p['models'] if s.cool.get((p['id'],m),0)<=s.now()]
    def record(s,p,m,ok,reason,ms):
        row={'ts':time.strftime('%Y-%m-%d %H:%M:%S'),'provider':p['id'],'model':m,'ok':ok,'reason':reason,'ms':ms}
        if not ok: s.cool[(p['id'],m)]=s.now()+COOLDOWN[reason]
        try:
            os.makedirs(os.path.dirname(s.log),exist_ok=True);open(s.log,'a').write(json.dumps(row)+'\n')
        except Exception: pass
    def one(s,p,m,prompt,timeout):
        t0=s.now()
        try:
            txt=s.t(p,m,prompt,timeout,s.key(p))
            if not txt.strip(): raise RuntimeError('empty response')
            s.record(p,m,True,'',int((s.now()-t0)*1000));return txt
        except Exception as e:
            s.record(p,m,False,classify(e),int((s.now()-t0)*1000));return None
    def chat(s,prompt,timeout=60,max_tries=6):
        n=0
        for p,m in s.pairs():
            if n>=max_tries: break
            n+=1;t=s.one(p,m,prompt,timeout)
            if t is not None: return p['id']+':'+m,t
        raise RuntimeError('no online model answered (tries=%d); use local fallback'%n)
    def fanout(s,prompt,k=3,timeout=60):
        ps=s.pairs()[:k]
        with cf.ThreadPoolExecutor(max(1,len(ps))) as ex: res=list(ex.map(lambda pm:(pm,s.one(pm[0],pm[1],prompt,timeout)),ps))
        good=[(pm,t) for pm,t in res if t]
        if not good: raise RuntimeError('fan-out: no model answered')
        best=max(good,key=lambda x:score(x[1],prompt))
        return best[0][0]['id']+':'+best[0][1],best[1],[(pm[0]['id']+':'+pm[1],bool(t)) for pm,t in res]
def score(t,prompt=''):
    """Heuristic only (not a quality judge): prefers substantive, non-refusal, non-repetitive answers near 80-1200 chars."""
    n=len(t);sc=min(n,1200)/1200*50
    if n<20: sc-=40
    w=t.lower().split();sc+=(len(set(w))/max(1,len(w)))*30
    if any(x in t.lower()[:80] for x in("i cannot","i can't","as an ai")): sc-=25
    return sc
def status(log=LOG,reg=REG):
    R=json.load(open(reg));rows=[]
    try: rows=[json.loads(l) for l in open(log) if l.strip()]
    except Exception: pass
    out=[]
    for p in R['providers']:
        for m in p['models']:
            r=[x for x in rows if x['provider']==p['id'] and x['model']==m]
            last=r[-1] if r else None;fails=[x for x in r if not x['ok']]
            out.append(dict(provider=p['id'],model=m,key_needed=p['key_needed'],ok=(last['ok'] if last else None),checks=len(r),failures=len(fails),last_failure=(fails[-1]['reason']+' at '+fails[-1]['ts'] if fails else None),last_ts=(last['ts'] if last else None)))
    return out
if __name__=='__main__':
    import sys
    s=status();json.dump(dict(generated=time.strftime('%Y-%m-%d %H:%M:%S'),models=s),open('/tmp/sc/router_status.json','w'),indent=1);print(len(s),'models in status')
