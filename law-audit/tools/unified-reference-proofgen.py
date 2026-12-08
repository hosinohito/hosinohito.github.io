"""Recompute unified reference membership against independent structure.py inventory and emit Lean proofs."""
import collections,gzip,json,sys
from pathlib import Path
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def norm(e):
 t=e['target'];law=e['targetLaw']
 if not law:return None
 if isinstance(t,list) and 1<=len(t)<=3 and all(isinstance(x,str) for x in t):
  return law,'main',tuple(zip(('Article','Paragraph','Item'),t))
 if isinstance(t,dict) and t.get('path'):
  return law,str(t['scopeIndex']),tuple(tuple(x) for x in t['path'])
 return None
def main(ledger,inventory,dest):
 dest=Path(dest);dest.mkdir(exist_ok=True);refs=collections.defaultdict(collections.Counter);c=collections.Counter()
 for r in rows(ledger):
  for e in r['evidence']:
   status=e['status'];k=norm(e)
   if k is None:
    c['other-form-'+e['family']]+=1;continue
   expect=True if status in ('exists','resolved') else False if status in ('absent','absent-candidate') else None
   if expect is None:c['unresolved-form']+=1;continue
   law,scope,path=k;refs[(law,scope)][(path,expect)]+=1;c['eligible-evidence']+=1
 inv=collections.defaultdict(collections.Counter)
 for law,rev,scope,path in rows(inventory):
  t,si=scope.rsplit(':',1);p=tuple(tuple(x) for x in path)
  if (law,si) in refs:inv[(law,si)][p]+=1
  if t=='MainProvision' and (law,'main') in refs:inv[(law,'main')][p]+=1
 keys=sorted(refs);files=[];disagreements=[]
 for start in range(0,len(keys),50):
  name=f'Unified{start//50:04d}.lean';files.append(name)
  with open(dest/name,'w') as f:
   f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
   for i,k in enumerate(keys[start:start+50],start):
    rr=refs[k];ii=inv[k];table=sorted(set(ii)|{p for p,e in rr});mapping={p:n for n,p in enumerate(table)}
    present=collections.defaultdict(int);multiple=collections.defaultdict(int);checks=collections.defaultdict(set)
    for p,n in mapping.items():
     if ii[p]>0:present[n//64]|=1<<(n%64)
     if ii[p]>1:multiple[n//64]|=1<<(n%64)
    for (p,exp),n in rr.items():
     count=ii[p];exists=count>0
     c['unique-target-claims']+=1;c['unique-target-actual-'+('duplicate' if count>1 else 'present' if count else 'absent')]+=1
     if exists!=exp:
      c['claim-disagreement-evidence']+=n;disagreements.append(dict(targetLaw=k[0],scope=k[1],path=p,claimedPresent=exp,actualCount=count,evidence=n))
     else:c['claim-agreement-evidence']+=n
     ix=mapping[p];checks[ix//64].add((ix%64,exists,count>1))
    f.write('-- '+str(k)+'\n')
    for j,g in sorted(checks.items()):
     f.write('-- '+json.dumps(table[j*64:(j+1)*64],ensure_ascii=False)+'\n')
     f.write(f'def present{i}_{j} : Nat := {present[j]}\ndef multiple{i}_{j} : Nat := {multiple[j]}\n')
     f.write(f'def check{i}_{j} : List (Nat × Bool × Bool) := ['+','.join(f'({b},{str(ex).lower()},{str(du).lower()})' for b,ex,du in sorted(g))+']\n')
     f.write(f'theorem valid{i}_{j} : check{i}_{j}.all (fun r => (present{i}_{j}.testBit r.1 == r.2.1) && (multiple{i}_{j}.testBit r.1 == r.2.2)) = true := by decide\n')
 result={'counts':c,'scopes':len(keys),'files':files,'disagreements':disagreements,'note':'Membership and duplicate path flags computed from independent structure inventory. Semantic identity, active status, ranges/annex/alias law-level references excluded here and handled separately.'}
 (dest/'manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(c,'scopes',len(keys),'files',len(files),'disagreements',len(disagreements))
if __name__=='__main__':main(*sys.argv[1:4])
