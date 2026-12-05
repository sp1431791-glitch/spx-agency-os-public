import json,sys,os,time
sys.path.insert(0,os.path.join(os.path.dirname(__file__),"..","bridge")); import ceo
S=json.load(open(os.path.join(os.path.dirname(__file__),"routing_set.json")))
def run(fn):
    ok=0; wrong=[]
    for t,exp in S:
        r=fn(t)
        if r==exp: ok+=1
        else: wrong.append((t[:50],exp,r))
    return ok,wrong
if __name__=="__main__":
    ok,w=run(lambda t:ceo.pick(t)[0]); print("keyword router: %d/%d correct (held=no role counts as wrong)"%(ok,len(S)))
    for x in w: print("  miss:",x)
