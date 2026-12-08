"""Join canonical citation sources and candidate target rules without equating citation with semantics."""
import collections,gzip,json,sys
from pathlib import Path
def lines(p):
 with gzip.open(p,'rt') as f:
  for line in f:yield json.loads(line)
def run(inv,refs,out):
 ids={};targets=collections.defaultdict(list);c=collections.Counter()
 for r in lines(inv):
  ids[r['sourceId']]=r['textHash']
  if '/MainProvision/' not in r['xmlPath']:continue
  p=tuple(x[1] for x in r['path']); tags=tuple(x[0] for x in r['path'])
  if not tags or tags[0]!='Article':continue
  for n in range(1,min(len(p),3)+1):
   if tags[:n]==('Article','Paragraph','Item')[:n]:targets[(r['law'],p[:n])].append(r['sourceId'])
 with gzip.open(out,'wt') as f:
  for r in lines(refs):
   c['all-citations']+=1
   if r['kind'] not in ('exact-name','law-number') or r['sourceLaw']==r['targetLaw']:continue
   c['external-citations']+=1
   if r['sourceId'] not in ids:c['source-not-rule-candidate']+=1;continue
   if ids[r['sourceId']]!=r['textHash']:c['source-hash-mismatch']+=1;continue
   c['source-linked']+=1
   t=targets.get((r['targetLaw'],tuple(r['targetPath'] or ())),[]) if r['status']=='exists' else []
   c['target-rule-candidates']+=len(t)
   c['citations-with-target-rule-candidates' if t else 'no-target-rule-candidate']+=1
   f.write(json.dumps({**r,'targetRuleCandidates':t},ensure_ascii=False)+'\n')
 return {'counts':c,'note':'Source ID is exact XML node plus selected law revision. Main-provision candidate target nodes are a set within the cited structural unit, not proven semantic dependencies. No candidate does not imply missing provision.'}
if __name__=='__main__':
 r=run(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
