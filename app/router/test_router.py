import sys,os,tempfile,json;sys.path.insert(0,os.path.dirname(__file__))
import online_router as R
REG={'providers':[
 {'id':'a','base_url':'x','key_needed':False,'key_ref':None,'models':['m1','m2'],'order':1},
 {'id':'b','base_url':'x','key_needed':True,'key_ref':'vault:b_key','models':['m3'],'order':2},
 {'id':'c','base_url':'x','key_needed':False,'key_ref':None,'models':['m4'],'order':3}]}
calls=[];clock=[1000.0]
def T(p,m,prompt,to,key):
    calls.append((p['id'],m,key))
    if m=='m1': raise urllib_err('HTTP Error 429: Too Many Requests')
    if m=='m2': raise RuntimeError('HTTP Error 402: Payment Required')
    if m=='m3': return 'keyed answer '*5
    return 'a reasonable answer with several different words in it, from model '+m
def urllib_err(s): return RuntimeError(s)
log=tempfile.mktemp()
r=R.Router(T,REG,log,lambda:clock[0],env={})
who,txt=r.chat('hi');assert who=='c:m4',who
assert [c[0] for c in calls]==['a','a','c'],calls   # b skipped: no key, never called
calls.clear();who,_=r.chat('hi');assert [c[:2] for c in calls]==[('c','m4')],calls  # cooldown skips a:m1,a:m2
clock[0]+=4000;calls.clear();r.chat('hi');assert calls[0][:2]==('a','m1')  # cooldown expired
r2=R.Router(T,REG,log,lambda:clock[0],env={'B_KEY':'TESTKEY'});r2.cool={}
w,t,det=r2.fanout('hi',k=4);assert len(det)==4 and dict(det)['a:m1'] is False;print('fanout best',w)
rows=[json.loads(l) for l in open(log)];reasons={x['reason'] for x in rows if not x['ok']};assert reasons=={'rate_limit','quota'},reasons
for e,c in[('timed out','timeout'),('HTTP Error 401','auth'),('Connection refused','down'),('weird','other')]: assert R.classify(e)==c
print('ALL PASS: 7 groups (order, no-key skip, cooldown, expiry, fan-out, reasons, classify). mocked transport, no network')
