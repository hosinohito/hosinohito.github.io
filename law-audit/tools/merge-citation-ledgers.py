"""Merge exact source spans and compare external parser evidence without erasing alternate analyses."""
import collections,gzip,json,sys
from pathlib import Path
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def k(r):return (r['sourceId'],r['offset'],r['end'])
def independent(e):return e['family'].startswith(('joubun-','alias-'))
def target(e):
 t=e.get('target')
 if isinstance(t,list):return (e['targetLaw'],tuple(t))
 if isinstance(t,dict) and isinstance(t.get('path'),list):return (e['targetLaw'],tuple(x[1] for x in t['path']))
 return None
def run(local,external,dst):
 merged={};by_node=collections.defaultdict(list);c=collections.Counter()
 for r in rows(local):
  key=k(r);assert key not in merged;merged[key]=r;by_node[key[0]].append(r)
 for r in rows(external):
  e=r.pop('evidence');key=k(r);c['independent-evidence']+=1
  overlaps=[a for a in by_node.get(key[0],[]) if r['offset']<a['end'] and a['offset']<r['end']]
  if overlaps:
   c['overlapping-independent-evidence']+=1
   t=target(e)
   if t is not None:
    matching=[x for a in overlaps for x in a['evidence'] if not independent(x) and target(x)==t]
    if matching:c['overlapping-target-agreement']+=1
    elif any(not independent(x) and target(x) is not None for a in overlaps for x in a['evidence']):c['overlapping-target-different']+=1
    else:c['overlapping-target-not-comparable']+=1
   else:c['overlapping-target-not-comparable']+=1
  if key in merged:
   a=merged[key]
   if any(a[x]!=r[x] for x in r):raise ValueError('different source on same span')
   a['evidence'].append(e);c['existing-span-evidence']+=1
  else:
   merged[key]={**r,'evidence':[e]};c['new-span-evidence']+=1
 with gzip.open(dst,'wt') as f:
  for key,a in sorted(merged.items()):
   c['unique-reference-spans']+=1
   c['evidence-records']+=len(a['evidence'])
   c['multiple-evidence-spans']+=len(a['evidence'])>1
   f.write(json.dumps(a,ensure_ascii=False,separators=(',',':'))+'\n')
 return {'counts':c,'note':'Same span merges evidence. Overlap target agreement compares structural unit only; scope/semantics may still differ. Overlapping different spans are not presumed duplicates.'}
if __name__=='__main__':
 r=run(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
