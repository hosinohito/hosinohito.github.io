"""Mutate the generated Lean proof inputs, with controls and neutral edits."""
import collections,json,re,subprocess,sys
from pathlib import Path
def run(proofdir,lean,out):
 out=Path(out);out.mkdir(exist_ok=True);files=sorted(Path(proofdir).glob('*.lean'));sample=[files[i*(len(files)-1)//11] for i in range(12)];result=[]
 prefix='import Std\nset_option maxHeartbeats 0\n'
 for i,f in enumerate(sample):
  raw=f.read_text();m=re.search(r'def present(\d+_\d+) : Nat := (\d+)\ndef multiple\1 : Nat := (\d+)\ndef check\1 : List \(Nat × Bool × Bool\) := \[(.*?)\]\ntheorem valid\1[^\n]+',raw)
  if not m:raise ValueError('missing proof '+str(f))
  n,p,du,claims=m.groups();p=int(p);du=int(du);bit=int(re.match(r'\((\d+),',claims)[1]);used={int(x) for x in re.findall(r'\((\d+),',claims)}
  free=next(x for x in range(65) if x not in used)
  orig=m[0]
  variants={
   'control':(orig,True),
   'target-presence-mutation':(orig.replace(f'def present{n} : Nat := {p}',f'def present{n} : Nat := {p^(1<<bit)}'),False),
   'target-duplicate-mutation':(orig.replace(f'def multiple{n} : Nat := {du}',f'def multiple{n} : Nat := {du^(1<<bit)}'),False),
   'claim-evidence-mutation':(orig.replace(claims,re.sub(r'\((\d+),(true|false),',lambda x:'('+x[1]+','+('false' if x[2]=='true' else 'true')+',',claims,count=1)),False),
   'neutral-unused-bit':(orig.replace(f'def present{n} : Nat := {p}',f'def present{n} : Nat := {p^(1<<free)}'),True)}
  for label,(src,expected) in variants.items():
   dst=out/f'{i:02d}-{label}.lean';dst.write_text(prefix+src+'\n')
   p0=subprocess.run([lean,str(dst)],capture_output=True,text=True)
   passed=p0.returncode==0;diag=p0.stdout+p0.stderr
   # A rejected mutant must be rejected on the theorem, not lexical or syntax failure.
   correct=passed if expected else (not passed and ('decide' in diag and 'false' in diag))
   result.append(dict(sample=f.name,type=label,expectedPass=expected,actualPass=passed,correct=bool(correct),diagnostic=diag[:450]))
 c=collections.Counter((r['type'],r['correct']) for r in result)
 summary={'counts':[dict(type=k,correct=v,count=n) for (k,v),n in sorted(c.items())],'rows':result}
 (out/'manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2));print(c)
 assert all(r['correct'] for r in result)
if __name__=='__main__':run(*sys.argv[1:4])
