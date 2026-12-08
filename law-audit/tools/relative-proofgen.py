"""Cross-check relative-reference target existence using separately extracted XML inventory,
then produce Lean proofs. Relative interpretation itself remains a conservative extraction.
Usage: python relative-proofgen.py output relative-proof
"""
import gzip,json,collections,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def key(path):return '/'.join(t+':'+v for t,v in path)
refs=collections.defaultdict(set);count=0
with gzip.open(p/(sys.argv[3] if len(sys.argv)>3 else 'relative-refs.jsonl.gz'),'rt') as f:
 for l in f:
  r=json.loads(l)
  if r['status']!='resolved':continue
  scope=r['scope']+':'+str(r['scopeIndex']);refs[(r['law'],r['revision'],scope)].add(key(r['target']));count+=1
inventory=collections.defaultdict(set)
with gzip.open(p/'provisions.jsonl.gz','rt') as f:
 for l in f:
  lid,rev,scope,path=json.loads(l)
  a=(lid,rev,scope)
  if a in refs:inventory[a].add(key(path))
missing=[(a,t) for a,ts in refs.items() for t in ts if t not in inventory[a]]
if missing:raise RuntimeError(f'Missing independently inventoried paths: {len(missing)}; {missing[:5]}')
keys=sorted(refs);chunks=[]
for start in range(0,len(keys),50):
 name=f'Batch{start//50:04d}.lean';chunks.append(name)
 with open(out/name,'w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  for i,a in enumerate(keys[start:start+50],start):
   kk=sorted(inventory[a]);mapping={s:n for n,s in enumerate(kk)}
   found=collections.defaultdict(int);group=collections.defaultdict(list)
   for s in kk:found[mapping[s]//64]|=1<<(mapping[s]%64)
   for s in refs[a]:group[mapping[s]//64].append(mapping[s]%64)
   f.write('-- '+str(a)+'\n')
   for j,vals in sorted(group.items()):
    f.write('-- index table: '+json.dumps(kk[j*64:(j+1)*64])+'\n')
    f.write(f'def inv{i}_{j} : Nat := {found[j]}\ndef refs{i}_{j} : List Nat := [{",".join(map(str,sorted(vals)))}]\n')
    f.write(f'theorem check{i}_{j} : refs{i}_{j}.all (fun r => inv{i}_{j}.testBit r) = true := by decide\n')
result={'occurrences':count,'unique':sum(map(len,refs.values())),'scopes':len(keys),'files':chunks}
(out/'manifest.json').write_text(json.dumps(result,indent=2))
print({k:v if k!='files' else len(v) for k,v in result.items()})
