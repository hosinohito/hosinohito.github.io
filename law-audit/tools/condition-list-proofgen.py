"""Independently verify enumerated child keys and prove quantified boolean structure."""
import collections,gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
rows=[];need=set();count=collections.Counter()
for l in gzip.open(p/'condition-lists.jsonl.gz','rt'):
 r=json.loads(l)
 if r['status']!='quantified-list':continue
 k=(r['law'],r['revision'],r['scope']+':'+str(r['scopeIndex']),tuple(map(tuple,r['path'])))
 rows.append((k,r));need.add(k)
inv=collections.defaultdict(set)
for l in gzip.open(p/'provisions.jsonl.gz','rt'):
 lid,rev,scope,path=json.loads(l)
 k=(lid,rev,scope,tuple(map(tuple,path[:-1])))
 if k in need:inv[k].add(path[-1][1])
mismatch=[]
sizes=collections.Counter()
for k,r in rows:
 if set(r['itemKeys'])!=inv[k]:mismatch.append({'key':k,'expected':r['itemKeys'],'inventory':sorted(inv[k])});continue
 sizes[(r['mode'],r['itemCount'])]+=1;count['verified']+=1
count['mismatch']=len(mismatch)
(out/'manifest.json').write_text(json.dumps({'counts':count,'sizes':[[a,b,c] for (a,b),c in sorted(sizes.items())],'mismatch':mismatch[:10]},ensure_ascii=False,indent=2))
assert not mismatch,mismatch[:5]
# General semantics independent of actual predicate content. Each observed size is nonempty.
with open(out/'ConditionLists.lean','w') as f:
 f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\ndef allCond (xs : List Bool) := xs.all id\ndef anyCond (xs : List Bool) := xs.any id\n')
 f.write('theorem any_empty : anyCond [] = false := by decide\ntheorem all_empty : allCond [] = true := by decide\n')
 f.write('theorem all_true (xs : List Bool) : allCond xs = true ↔ ∀ b ∈ xs, b = true := by simp [allCond, List.all_eq_true]\n')
 f.write('theorem any_true (xs : List Bool) : anyCond xs = true ↔ ∃ b ∈ xs, b = true := by simp [anyCond, List.any_eq_true]\n')
 for i,(mode,size) in enumerate(sorted(sizes)):
  f.write(f'theorem observed{i} : (List.replicate {size} true).all id = true ∧ (List.replicate {size} false).any id = false := by decide\n')
print(count,len(sizes))
