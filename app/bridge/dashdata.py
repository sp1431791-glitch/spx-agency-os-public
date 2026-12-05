"""Builds /tmp/sc/dashdata.json for the Command Center page. Only real files and /proc readings."""
import json,os,time,glob,collections,shutil
SC='/tmp/sc';APP=os.path.expanduser('~/agency_deploy/app')
def J(p,d=None):
    try: return json.load(open(p))
    except Exception: return d
def L(p,n=8):
    try: return [json.loads(l) for l in open(p) if l.strip()][-n:]
    except Exception: return []
def cpu():
    def r():
        a=list(map(int,open('/proc/stat').readline().split()[1:]));return sum(a),a[3]+a[4]
    t1,i1=r();time.sleep(0.4);t2,i2=r();return round(100*(1-(i2-i1)/max(1,t2-t1)))
def mem():
    m={l.split(':')[0]:int(l.split()[1]) for l in open('/proc/meminfo')};return round(100*(1-m['MemAvailable']/m['MemTotal'])),round(m['MemTotal']/1048576,1)
def build():
    T=J(SC+'/tasks.json',{}).get('tasks',[]);st=collections.Counter(t['status'] for t in T)
    try:
        import taskdb; ac=taskdb.counts(); st.update(ac['status']); ARCH=ac['total']
    except Exception: ARCH=0
    ros=J(SC+'/roster.json',{}).get('roster',[]);role={r['id']:r for r in ros}
    cur={}
    for t in T:
        if t['status'] in('doing','review') and t.get('role'): cur[t['role']]=t
    agents=[dict(id=r['id'],name=r['name'],dept=r['dept'],status=(cur[r['id']]['status'] if r['id'] in cur else 'idle'),task=(cur[r['id']]['title'][:80] if r['id'] in cur else '')) for r in ros]
    sc=J(SC+'/selfcheck.json',{});dis=L(SC+'/dispatch.jsonl',6)
    fin=[t for t in T if t.get('finished')];fin.sort(key=lambda t:t['finished']);feed=[dict(ts=t['finished'],id=t['id'],role=t.get('role'),status=t['status'],title=t['title'][:90]) for t in fin[-7:]]
    bl=[t for t in T if t['status']=='blocked'][-2:]
    rs=J(SC+'/router_status.json',{}).get('models',[]);prov=collections.OrderedDict()
    for m in rs:
        p=prov.setdefault(m['provider'],dict(provider=m['provider'],key=m['key_needed'],ok=[],fail=0,last=None))
        p['ok'].append(m['ok']);p['fail']+=m['failures'];p['last']=m['last_failure'] or p['last']
    llm=[dict(provider=p['provider'],key=p['key'],state=('green' if any(x is True for x in p['ok']) else 'red' if any(x is False for x in p['ok']) else 'grey'),last=p['last']) for p in prov.values()]
    kn=J(SC+'/db/knowledge.json',{}).get('entries',[])
    v=L(SC+'/verdicts.jsonl',100000);dk=shutil.disk_usage('/')
    ram,tot=mem()
    return dict(generated=time.strftime('%Y-%m-%d %H:%M:%S'),tasks=len(T)+ARCH,status=dict(st),roles=len(ros),agents=agents,
      services=[dict(name=c['check'],ok=c['ok'],detail=c['detail']) for c in sc.get('checks',[])],selfcheck_ts=sc.get('ts'),selfcheck_ok=sc.get('ok'),
      timeline=[dict(ts=d['ts'],task=d['task'],to=d['to'],title=d['title'][:70]) for d in dis],feed=feed,blocked_recent=[dict(id=t['id'],role=t.get('role'),title=t['title'][:70]) for t in bl],
      llm=llm,memory=dict(knowledge=len(kn),verdicts=len(v),verdict_pass=sum(x['verdict']=='pass' for x in v),skills=len(glob.glob(APP+'/**/SKILL.md',recursive=True))),
      sys=dict(cpu=cpu(),ram=ram,disk=round(100*dk.used/dk.total),ram_gb=tot))
if __name__=='__main__':
    _last=0
    while True:
        if time.time()-_last>600:
            _last=time.time()
            try:
                import taskdb; n_=taskdb.archive(SC)
                if n_: open('/tmp/archive.log','a').write('%s moved %d\n'%(time.strftime('%F %T'),n_))
            except Exception as e3: open('/tmp/dashdata.err','a').write('archive: '+str(e3)+'\n')
        try:
            d=build();json.dump(d,open(SC+'/dashdata.json.tmp','w'));os.replace(SC+'/dashdata.json.tmp',SC+'/dashdata.json')
            try:
                import sys; sys.path.insert(0,APP+'/tools'); import scorecard; scorecard.WEB=SC; sc_=scorecard.build(); json.dump(sc_,open(SC+'/scorecard.json.tmp','w'),indent=1); os.replace(SC+'/scorecard.json.tmp',SC+'/scorecard.json')
            except Exception as e2: open('/tmp/dashdata.err','a').write('scorecard: '+str(e2)+'\n')
        except Exception as e: open('/tmp/dashdata.err','a').write(str(e)+'\n')
        if os.environ.get('ONCE'): break
        time.sleep(20)
