"""Verify membership/nonmembership of normalized third-party targets against official XML.
Scope: main provision Article/Paragraph/Item; extraction and interpretation not proved.
"""
import collections,gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1]);dest=Path(sys.argv[2]);dest.mkdir(exist_ok=True)
refs=collections.defaultdict(set);counts=collections.Counter()
input_name=sys.argv[3] if len(sys.argv)>3 else 'joubun-verified-refs.jsonl.gz'
for l in gzip.open(p/input_name,'rt'):
 src,site,dst,k,status,q,t=json.loads(l);refs[dst].add(('/'.join(k),status=='exists'));counts[status]+=1
inv=collections.defaultdict(set)
for l in gzip.open(p/'provisions.jsonl.gz','rt'):
 law,rev,scope,path=json.loads(l)
 if law not in refs or not scope.startswith('MainProvision:'):continue
 if tuple(x[0] for x in path) in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]:inv[law].add('/'.join(x[1] for x in path))
laws=sorted(refs);files=[];checked=0
for start in range(0,len(laws),50):
 name=f'Joubun{start//50:04d}.lean';files.append(name)
 with open(dest/name,'w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  for i,lid in enumerate(laws[start:start+50],start):
   kk=inv[lid];rr=refs[lid]
   assert all((k in kk)==s for k,s in rr),(lid,rr)
   table=sorted(kk|{k for k,s in rr});indexes={k:n for n,k in enumerate(table)}
   found=collections.defaultdict(int);groups=collections.defaultdict(list)
   for k in kk:found[indexes[k]//64]|=1<<(indexes[k]%64)
   for k,s in rr:groups[indexes[k]//64].append((indexes[k]%64,s))
   f.write('-- '+lid+'\n')
   for j,g in sorted(groups.items()):
    f.write('-- index table: '+json.dumps(table[j*64:(j+1)*64])+'\n')
    f.write(f'def inv{i}_{j} : Nat := {found[j]}\ndef refs{i}_{j} : List (Nat × Bool) := ['+','.join(f'({n},{str(s).lower()})' for n,s in sorted(g))+']\n')
    f.write(f'theorem check{i}_{j} : refs{i}_{j}.all (fun r => inv{i}_{j}.testBit r.1 == r.2) = true := by decide\n')
   checked+=len(rr)
res={'occurrences':counts,'uniqueTargets':checked,'laws':len(laws),'files':files}
(dest/'manifest.json').write_text(json.dumps(res,indent=2));print({k:len(v) if k=='files' else v for k,v in res.items()})
