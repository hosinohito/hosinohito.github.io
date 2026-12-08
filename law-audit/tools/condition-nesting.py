"""Count explicit all/any quantifier nesting, distinguishing ambiguous scopes.
The edges certify XML hierarchy, not that a child's entire legal predicate equals its list.
"""
import collections,gzip,json,sys
from pathlib import Path
def key(r):return (r['law'],r['revision'],r['scope']+':'+str(r['scopeIndex']),tuple(map(tuple,r['path'])))
def nest(rows,inventory):
 groups=collections.defaultdict(list)
 for r in rows:
  if r['status']=='quantified-list':groups[key(r)].append(r)
 unique={k:v[0] for k,v in groups.items() if len(v)==1}
 edges=[];counts=collections.Counter()
 counts['uniqueScopes']=len(unique);counts['ambiguousScopes']=len(groups)-len(unique)
 for k,c in unique.items():
  path=k[-1]
  if len(path)<2:continue
  pk=(*k[:-1],path[:-1]);p=unique.get(pk)
  if not p:continue
  tag='Item' if path[-2][0]=='Paragraph' else 'Subitem1' if path[-2][0]=='Item' else 'Subitem'+str(int(path[-2][0][7:])+1) if path[-2][0].startswith('Subitem') else None
  if path[-1][0]!=tag or path[-1][1] not in p['itemKeys']:continue
  if k not in inventory or pk not in inventory:
   counts['inventoryMismatch']+=1;continue
  edges.append({'law':k[0],'revision':k[1],'scope':k[2],'parentPath':path[:-1],'childPath':path,'parentMode':p['mode'],'childMode':c['mode'],'parentCount':p['itemCount'],'childCount':c['itemCount']})
  counts[p['mode']+'_'+c['mode']]+=1
 counts['edges']=len(edges)
 return counts,edges
def main():
 p=Path(sys.argv[1]);rows=[json.loads(l) for l in gzip.open(p/'condition-lists.jsonl.gz','rt')]
 wanted={key(r) for r in rows if r['status']=='quantified-list'};inventory=set()
 for l in gzip.open(p/'provisions.jsonl.gz','rt'):
  lid,rev,scope,path=json.loads(l);k=(lid,rev,scope,tuple(map(tuple,path)))
  if k in wanted:inventory.add(k)
 counts,edges=nest(rows,inventory);assert not counts['inventoryMismatch']
 forms=collections.Counter((e['parentMode'],e['childMode'],e['parentCount'],e['childCount']) for e in edges)
 result={'counts':counts,'forms':[[*x,n] for x,n in sorted(forms.items())],'examples':edges[:20]}
 (p/'condition-nesting-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts,'forms',len(forms))
 with gzip.open(p/'condition-nesting.jsonl.gz','wt') as f:
  for e in edges:f.write(json.dumps(e,ensure_ascii=False)+'\n')
if __name__=='__main__':main()
