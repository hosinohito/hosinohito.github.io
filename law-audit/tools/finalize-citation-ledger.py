"""Attach review states and historical-context evidence to the complete located reference ledger."""
import collections,gzip,importlib.util,json,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('merge-citation-ledgers.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def state(r,hist):
 ev=r['evidence'];targets={t for e in ev if (t:=m.target(e)) is not None}
 possible_conflict=any(a[0]!=b[0] or (a[1]!=b[1] and a[1][:len(b[1])]!=b[1] and b[1][:len(a[1])]!=a[1]) for a in targets for b in targets)
 statuses={e['status'] for e in ev}
 if hist:return 'possible-historical-target'
 if possible_conflict:return 'competing-targets'
 if any(x in statuses for x in ('absent','absent-candidate','missing','not-found')):return 'target-absence-candidate'
 if any(x in statuses for x in ('exists','resolved','ordered','exact-current-title','prior-explicit-alias')):return 'target-candidate'
 return 'target-unresolved'
def run(src,historical,out):
 hist={m.k(r):r for r in m.rows(historical)};c=collections.Counter();status=collections.Counter();used=set()
 with gzip.open(out,'wt') as f:
  for r in m.rows(src):
   key=m.k(r);h=hist.get(key)
   if h:used.add(key)
   v=state(r,h);c[v]+=1;c['total']+=1
   for e in r['evidence']:status[e['status']]+=1
   row={**r,'reviewState':v}
   if h:row['historicalContext']={'status':h['status'],'markers':h['markers']}
   f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
 assert used==set(hist)
 return {'states':c,'evidenceStatuses':status,'historicalTags':len(hist),'note':'Each located source span has an explicit review state. Target-candidate is not a verified semantic reading. Potential historical targets are not assumed to reference the latest target version. Unlocated external evidence is retained in a separate unresolved ledger.'}
if __name__=='__main__':
 r=run(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
