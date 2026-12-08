"""Generate Lean proofs of extracted reference targets versus official XML index.
Each theorem independently compares expected status to membership in the target-law index.
The extraction and scope assumptions remain outside the proof.
"""
import gzip,json,collections,sys
from pathlib import Path
p=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
keys=collections.defaultdict(set)
with gzip.open(p/'provisions.jsonl.gz','rt') as f:
 for l in f:
  lid,rev,scope,path=json.loads(l)
  if not scope.startswith('MainProvision:'):continue
  if tuple(x[0] for x in path) not in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]:continue
  keys[lid].add('/'.join(x[1] for x in path))
refs=collections.defaultdict(set);count=collections.Counter();errors=[]
with gzip.open(p/'typed-refs.jsonl.gz','rt') as f:
 for l in f:
  src,site,dst,path,basis,status,quote,context=json.loads(l)
  if status=='unresolved':continue
  k='/'.join(path);expected=status=='exists'
  if (k in keys[dst])!=expected:errors.append([src,site,dst,path,status]);continue
  count[status]+=1;refs[dst].add((k,expected))
if errors:
 print('Extraction/inventory disagree:',len(errors),errors[:5]);sys.exit(1)
# Strings are ASCII numeric paths; integer mapping preserves distinct keys.
def code(s):
 return json.dumps(s,ensure_ascii=False)
laws=sorted(refs);chunks=[];unique=sum(len(r) for r in refs.values())
for start in range(0,len(laws),25):
 name=f'Batch{start//25:04d}.lean';chunks.append(name)
 with open(out/name,'w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  for i,lid in enumerate(laws[start:start+25],start):
   kk=sorted(keys[lid]);rr=sorted(refs[lid]);mapping={s:n for n,s in enumerate(sorted(set(kk)|{s for s,_ in rr}))}
   # Finite sets of provisions are represented as 64-bit blocks, with
   # an explicit path-to-index table. Each bit comes from the inventory,
   # never from the reference status. Check all observed distinct targets.
   groups=collections.defaultdict(list)
   for k,v in rr:groups[mapping[k]//64].append((mapping[k]%64,v))
   found=collections.defaultdict(int)
   for k in kk:found[mapping[k]//64]|=1<<(mapping[k]%64)
   f.write(f'-- {lid}\n')
   for j,group in sorted(groups.items()):
    table=list(mapping)[j*64:(j+1)*64]
    f.write(f'-- index table for block {j}: {json.dumps(table)}\n')
    f.write(f'def provisions{i}_{j} : Nat := {found[j]}\n')
    f.write(f'def refs{i}_{j} : List (Nat × Bool) := [{",".join(f"({k}, {str(v).lower()})" for k,v in group)}]\n')
    f.write(f'theorem check{i}_{j} : refs{i}_{j}.all (fun r => provisions{i}_{j}.testBit r.1 == r.2) = true := by decide\n')
(out/'manifest.json').write_text(json.dumps({'occurrences':count,'unique':unique,'laws':len(laws),'files':chunks},indent=2))
print('occurrences',count,'unique',unique,'laws',len(laws),'files',len(chunks))
