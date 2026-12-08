"""Independently verify complete relative span sequences, not merely endpoint existence."""
import gzip,json,collections,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def tup(x):return tuple(map(tuple,x))
groups={};orders=collections.defaultdict(list)
with gzip.open(p/'relative-group-refs.jsonl.gz','rt') as f:
 for line in f:
  r=json.loads(line);g=(r['law'],r['revision'],r['scope']+':'+str(r['scopeIndex']))
  ts=tuple(tup(t) for t in r['targets']);key=(g,tup(r['path']),r['reference'],ts)
  groups[key]=True
wanted={k[0] for k in groups}
with gzip.open(p/'provisions.jsonl.gz','rt') as f:
 for line in f:
  lid,rev,scope,raw=json.loads(line);g=(lid,rev,scope);t=tup(raw)
  if g in wanted and t[-1][0] in ('Article','Paragraph','Item'):
   orders[(g,t[:-1],t[-1][0])].append(t)
shapes=set();errors=[];ambiguous=0
for g,source,ref,targets in groups:
 first=targets[0];src=source[:len(first)]
 order=orders[(g,first[:-1],first[-1][0])]
 if any(order.count(t)!=1 for t in (src,*targets)):ambiguous+=1;continue
 i=order.index(src);actual=tuple(order.index(t) for t in targets);forward=ref.startswith('次')
 start=i+1 if forward else i-len(targets)
 expected=tuple(range(start,start+len(targets)))
 if actual!=expected:errors.append((g,source,ref,actual,expected));continue
 shapes.add((i,forward,actual))
if errors:raise ValueError(f'independent disagreement {len(errors)}: {errors[:5]}')
files=[]
shapes=sorted(shapes)
for pos in range(0,len(shapes),100):
 name=f'Span{pos//100:04d}.lean';files.append(name)
 with (out/name).open('w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  for j,(i,forward,ords) in enumerate(shapes[pos:pos+100]):
   f.write(f'def actual{j} : List Nat := [{",".join(map(str,ords))}]\n')
   f.write(f'theorem span{j} : actual{j} = (List.range {len(ords)}).map (fun n => n + {i+1 if forward else i-len(ords)}) := by decide\n')
res={'groups':len(groups),'verifiedGroups':len(groups)-ambiguous,'ambiguousInventory':ambiguous,'uniqueShapes':len(shapes),'files':files}
(out/'span-manifest.json').write_text(json.dumps(res,indent=2));print(res)
