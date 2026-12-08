"""Independently verify adjacency by the existing provision inventory's document order.
Generate compact Lean checks over extracted ordinal pairs. Not a proof of language interpretation.
"""
import gzip,json,collections,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def tup(path):return tuple(map(tuple,path))
refs=collections.defaultdict(list)
with gzip.open(p/'relative-refs.jsonl.gz','rt') as f:
 for l in f:
  r=json.loads(l)
  if r['status']!='resolved':continue
  group=(r['law'],r['revision'],r['scope']+':'+str(r['scopeIndex']))
  dest=tup(r['target']);src=tup(r['path'][:len(dest)])
  refs[group].append((src,dest,r['reference'].startswith('次')))
orders=collections.defaultdict(list)
with gzip.open(p/'provisions.jsonl.gz','rt') as f:
 for l in f:
  law,rev,scope,path=json.loads(l);g=(law,rev,scope);path=tup(path)
  if g not in refs or path[-1][0] not in ('Article','Paragraph','Item'):continue
  orders[(g,path[:-1],path[-1][0])].append(path)
pairs=collections.Counter();errors=[];total=0;dups=0
for g,rs in refs.items():
 for src,dst,forward in rs:
  order=orders[(g,dst[:-1],dst[-1][0])]
  if src not in order or dst not in order or order.count(src)!=1 or order.count(dst)!=1:
   dups+=1;continue
  s=order.index(src);d=order.index(dst)
  if (s+1==d if forward else d+1==s):pairs[(s,d,forward)]+=1;total+=1
  else:errors.append((g,src,dst,forward,s,d))
if errors:raise RuntimeError(f'{len(errors)} adjacency disagreements: {errors[:5]}')
triples=sorted(pairs);files=[]
for i in range(0,len(triples),256):
 name=f'Adj{i//256:04d}.lean';files.append(name)
 with open(out/name,'w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  f.write('def pairs : List (Nat × Nat × Bool) := ['+','.join(f'({s},{d},{str(b).lower()})' for s,d,b in triples[i:i+256])+']\n')
  f.write('theorem adjacent : pairs.all (fun (s,d,forward) => if forward then s+1 == d else d+1 == s) = true := by decide\n')
res={'verifiedOccurrences':total,'uniqueOrdinalPairs':len(triples),'ambiguousInventoryPaths':dups,'files':files}
(out/'adjacency-manifest.json').write_text(json.dumps(res,indent=2));print(res)
