import trace,json,concurrent.futures,sys
from pathlib import Path
T='426M60000400001';S='332M50000040015';literal='経済産業省関係産業競争力強化法施行規則第六条第二項第二号'
def check(r):
 id=r['law_revision_id'];p=Path('candidate-'+id+'.json')
 try:
  a=json.loads(p.read_text()) if p.exists() else trace.get('law_data/'+id)
  if not p.exists():p.write_text(json.dumps(a,ensure_ascii=False))
  main=next(trace.nodes(a['law_full_text'],'MainProvision'))
  result=[]
  for ar in trace.nodes(main,'Article'):
   n=ar.get('attr',{}).get('Num')
   if id.startswith(T) and n in ['6','6_2','6_3']:
    result.append([n,trace.flatten(ar)[:1500]])
   if id.startswith(S):
    for s in trace.nodes(ar,'Sentence'):
     q=trace.flatten(s)
     if literal in q:result.append([n,q[:400]])
  return {'revision':id,'date':r['amendment_enforcement_date'],'data':result}
 except Exception as e:return {'revision':id,'date':r['amendment_enforcement_date'],'error':str(e)}
Path('output').mkdir(exist_ok=True)
rs=[]
for lid in [T,S]:
 p=Path('candidate-'+lid+'-revisions.json')
 if not p.exists():p.write_text(json.dumps(trace.get('law_revisions/'+lid)['revisions'],ensure_ascii=False,indent=2))
 r=json.loads(p.read_text())
 if lid==T:rs.extend(x for x in r if '2025-04-01'<=x['amendment_enforcement_date']<='2026-12-08')
 else:
  rs.extend(x for x in r if x['amendment_enforcement_date'] in ('2025-04-01','2026-03-31','2026-04-01','2026-05-21','2026-06-25','2026-07-31','2026-09-01','2026-12-03'))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as p:out=list(p.map(check,rs))
Path('output/investment-trace-raw.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
for r in out:
 print(r['revision'],r.get('error') or [(a,t[:100]) for a,t in r['data']])
