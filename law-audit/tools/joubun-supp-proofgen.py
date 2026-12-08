"""Independently count supplement scopes matching third-party explicit supplementary keys.
The target amendment law is not inferred; multiple scopes are marked ambiguous.
"""
import gzip,json,collections,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
refs=collections.defaultdict(set);occ=0
for l in gzip.open(p/'joubun-verified-refs.jsonl.gz','rt'):
 src,site,dst,k,status,q,t=json.loads(l)
 if '附則' in q:refs[dst].add('/'.join(k));occ+=1
indexes=collections.defaultdict(lambda:collections.defaultdict(set))
for l in gzip.open(p/'provisions.jsonl.gz','rt'):
 lid,rev,sc,path=json.loads(l)
 if lid in refs and sc.startswith('SupplProvision:') and tuple(x[0] for x in path) in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]:
  indexes[lid]['/'.join(x[1] for x in path)].add(sc)
files=[];counts=collections.Counter()
for i,(lid,rs) in enumerate(sorted(refs.items())):
 if i%25==0:
  if i:f.close()
  name=f'Supp{i//25:04d}.lean';files.append(name);f=open(out/name,'w');f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
 # encode only requested keys; each output entry is a real scope containing that key.
 real=[k for k in sorted(rs) for scope in indexes[lid][k]]
 checks=[(k,len(indexes[lid][k])) for k in sorted(rs)]
 for k,n in checks:counts['none' if not n else 'one' if n==1 else 'multiple']+=1
 f.write(f'-- {lid}\ndef scopes{i} : List String := '+json.dumps(real)+'\n')
 f.write(f'def refs{i} : List (String × Nat) := ['+','.join(f'({json.dumps(k)},{n})' for k,n in checks)+']\n')
 f.write(f'theorem check{i} : refs{i}.all (fun r => scopes{i}.count r.1 == r.2) = true := by decide\n')
if refs:f.close()
res={'occurrences':occ,'laws':len(refs),'uniqueCounts':counts,'files':files};(out/'manifest.json').write_text(json.dumps(res,indent=2));print(res)
