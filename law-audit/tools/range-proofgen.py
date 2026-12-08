"""Cross-check range endpoint positions with independent XML provision order; generate Lean proof."""
import collections,gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def tup(path):return tuple(map(tuple,path))
records=collections.defaultdict(list)
for l in gzip.open(p/'range-refs.jsonl.gz','rt'):
 r=json.loads(l);kind=r['kind'];scope='MainProvision:'+str(r['scopeIndex']);prefix=() if kind=='Article' else tup(r['path'][:1 if kind=='Paragraph' else 2])
 records[(r['law'],r['revision'],scope,prefix,kind)].append(r)
orders=collections.defaultdict(list)
for l in gzip.open(p/'provisions.jsonl.gz','rt'):
 law,rev,scope,path=json.loads(l);path=tup(path);key=(law,rev,scope,path[:-1],path[-1][0])
 if key in records:orders[key].append(path[-1][1])
pairs=set();checked=0
for key,rs in records.items():
 order=orders[key]
 for r in rs:
  if r['status'] not in ('ordered','reversed'):continue
  assert order.count(r['lo'])==order.count(r['hi'])==1,(key,r)
  a,b=map(order.index,[r['lo'],r['hi']]);assert [a,b]==r['positions'],(key,r,a,b)
  pairs.add((a,b,r['status']=='ordered'));checked+=1
pairs=sorted(pairs);files=[]
for i in range(0,len(pairs),200):
 name=f'Range{i//200:04d}.lean';files.append(name)
 with open(out/name,'w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  f.write('def pairs : List (Nat × Nat × Bool) := ['+','.join(f'({a},{b},{str(c).lower()})' for a,b,c in pairs[i:i+200])+']\n')
  f.write('theorem rangeOrder : pairs.all (fun (a,b,c) => decide (a <= b) == c) = true := by decide\n')
res={'occurrences':checked,'uniqueOrderForms':len(pairs),'files':files}
(out/'manifest.json').write_text(json.dumps(res));print(res)
