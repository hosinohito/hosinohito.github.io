"""Check explicit deletion status consistency with independently derived structure; emit Lean status checks."""
import collections,gzip,json,sys
from pathlib import Path
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def run(targets,inventory,out):
 out=Path(out);out.mkdir(exist_ok=True)
 data=list(rows(targets));ids={(r['law'],r['scope'],tuple(tuple(x) for x in r['path'])):r for r in data};ind=collections.Counter()
 for law,rev,scope,path in rows(inventory):
  t,si=scope.rsplit(':',1);path=tuple(tuple(x) for x in path)
  for k in [(law,si,path)]+([(law,'main',path)] if t=='MainProvision' else []):
   if k in ids:ind[k]+=1
 for k,r in ids.items():
  assert r['presentCount']==ind[k],(k,r['presentCount'],ind[k])
  assert 0<=r['explicitDeletedCount']<=r['presentCount']
 counts=collections.Counter();files=[]
 for start in range(0,len(data),4096):
  f=out/f'Deletion{start//4096:03d}.lean';files.append(f.name)
  with f.open('w') as o:
   o.write('import Std\nset_option maxHeartbeats 0\n')
   for j,i in enumerate(range(start,min(start+4096,len(data)),64)):
    chunk=data[i:i+64];deleted=present=multiple=0;claims=[]
    for b,r in enumerate(chunk):
     k=(r['law'],r['scope'],tuple(tuple(x) for x in r['path']));n=ind[k];d=r['explicitDeletedCount']
     present|=int(n>0)<<b;multiple|=int(n>1)<<b;deleted|=int(d>0)<<b
     expect={'absent':(False,False,False),'duplicate':(True,True,d>0),'explicit-deletion':(True,False,True),'present-not-marked-deleted':(True,False,False)}[r['status']]
     claims.append((b,*expect));counts[r['status']]+=1
    o.write(f'def present{j} : Nat := {present}\ndef multiple{j} : Nat := {multiple}\ndef deleted{j} : Nat := {deleted}\n')
    expected_masks=[sum(int(row[k])<<row[0] for row in claims) for k in (1,2,3)]
    o.write(f'def expectedPresent{j} : Nat := {expected_masks[0]}\ndef expectedMultiple{j} : Nat := {expected_masks[1]}\ndef expectedDeleted{j} : Nat := {expected_masks[2]}\n')
    o.write(f'theorem verify{j} : present{j} = expectedPresent{j} ∧ multiple{j} = expectedMultiple{j} ∧ deleted{j} = expectedDeleted{j} := by decide\n')

 result={'counts':counts,'targets':len(data),'structureMismatches':0,'files':files}
 (out/'manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts,len(files))
if __name__=='__main__':run(*sys.argv[1:4])
