"""Phase 1 audit: capability matrix built only from real logs. No invented agents/tools."""
import json,collections,os,re,glob,datetime
SC='/tmp/sc'; APP=os.path.expanduser('~/agency_deploy/app')
tasks=json.load(open(f'{SC}/tasks.json'))['tasks']
roster={r['id']:r for r in json.load(open(f'{SC}/roster.json'))['roster']}
ver=[json.loads(l) for l in open(f'{SC}/verdicts.jsonl') if l.strip()]
rows=[]
for rid in sorted(set(roster)|{f[:-3] for f in os.listdir(f'{APP}/roles')}):
    ts=[t for t in tasks if t.get('role')==rid]
    st=collections.Counter(t['status'] for t in ts)
    v=[x for x in ver if x['role']==rid]; p=sum(x['verdict']=='pass' for x in v); f=sum(x['verdict']=='fail' for x in v)
    fails=[x['reason'][:90] for x in v if x['verdict']=='fail'][-2:]
    prov=collections.Counter(t.get('provider','?') for t in ts if t.get('provider'))
    sk=sum(len(t.get('skills_used') or []) for t in ts)
    rp=f'{APP}/roles/{rid}.md'; spec=open(rp).read() if os.path.exists(rp) else ''
    score=round(100*p/(p+f)) if p+f>=3 else None
    need=('no verdicts yet: run 3 practice tasks' if p+f<3 else ('fix: '+fails[-1] if f else 'maintain'))
    rows.append(dict(agent=rid,dept=(roster.get(rid) or {}).get('dept','(not on roster)'),kind=(roster.get(rid) or {}).get('kind',''),
      has_role_file=bool(spec),role_words=len(spec.split()),tasks=dict(st),verdict_pass=p,verdict_fail=f,top_provider=(prov.most_common(1) or [('none',0)])[0][0],
      skills_used=sk,recent_fail_reasons=fails,score_pass_rate=score,training_need=need))
tot=collections.Counter(t['status'] for t in tasks)
out=dict(generated=datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),label='Real logs only. score = verifier pass rate (needs >=3 verdicts), an internal check, not an owner or external verdict.',
  totals=dict(tasks=len(tasks),status=dict(tot),roles=len(rows),skill_md=len(glob.glob(f'{APP}/skills/**/SKILL.md',recursive=True))),
  tools_real=['local GGUF models (llama.cpp)','ovh-anon + pollinations online providers (currently 429/402)','Chrome headless screenshots','Obscura 0.2.8 CDP (not wired to roles)','verifier','self-upgrade loop','approvals state machine (no send code)'],
  missing_roles_spec_only=['Risk/Quality lead (QA Lead partly covers)','Product/Innovation lead','Data/BI analyst (Finance Watch partly covers)','Creative director (Designer and Video Director partly cover)'],
  agents=rows)
json.dump(out,open(f'{SC}/bootcamp/matrix.json','w'),indent=1)
open(f'{APP}/bootcamp/matrix.json','w').write(json.dumps(out,indent=1))
print(out['totals']);
for r in rows: print(r['agent'][:20].ljust(21),r['dept'][:10].ljust(11),r['tasks'],r['verdict_pass'],r['verdict_fail'],r['score_pass_rate'])
