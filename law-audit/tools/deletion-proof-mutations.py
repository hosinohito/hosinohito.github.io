"""Check actual deletion-bit mutations are rejected by Lean, not by parsing errors."""
import json,re,subprocess,sys
from pathlib import Path
def run(proofdir,lean,out):
 out=Path(out);out.mkdir(exist_ok=True);results=[];samples=[]
 for f in sorted(Path(proofdir).glob('*.lean')):
  for m in re.finditer(r'def present(\d+) : Nat := (\d+)\ndef multiple\1 : Nat := (\d+)\ndef deleted\1 : Nat := (\d+)\ndef expectedPresent\1 : Nat := (\d+)\ndef expectedMultiple\1 : Nat := (\d+)\ndef expectedDeleted\1 : Nat := (\d+)\ntheorem verify\1[^\n]+',f.read_text()):
   if int(m[4])!=0:
    samples.append((f.name,m));break
  if len(samples)==8:break
 assert len(samples)==8
 for i,(f,m) in enumerate(samples):
  n=m[1];d=int(m[4]);bit=(d&-d).bit_length()-1;original=m[0]
  for label,new,expected in [('control',d,True),('mutation',d^(1<<bit),False),('neutral',d,True),('padding-mutation',d^(1<<64),False)]:
   src=original.replace(f'def deleted{n} : Nat := {d}',f'def deleted{n} : Nat := {new}')
   if label=='neutral':src+='\ndef unrelatedMask : Nat := '+str(d^(1<<64))
   dst=out/f'{i}-{label}.lean';dst.write_text('import Std\nset_option maxHeartbeats 0\n'+src+'\n')
   p=subprocess.run([lean,str(dst)],capture_output=True,text=True);diag=p.stdout+p.stderr
   match=(p.returncode==0 if expected else p.returncode!=0 and 'decide' in diag and 'false' in diag)
   results.append(dict(file=f,variant=label,expectedPass=expected,passed=p.returncode==0,correct=bool(match),diagnostic=diag[:400]))
 assert all(r['correct'] for r in results)
 (out/'manifest.json').write_text(json.dumps({'sampleBlocks':len(samples),'proofEncoding':'full mask equality','neutralControl':'unrelated definition; padding bits are also checked by the current encoding','variants':results},indent=2));print('PASS',len(results))
if __name__=='__main__':run(*sys.argv[1:4])
