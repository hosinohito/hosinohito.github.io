"""Reproduce the remaining B3 mechanical checks and their Lean checks.
Manually reviewed candidate records remain independent inputs.
"""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for k in ('archive','baseline','delegations','destination'):p.add_argument(k,type=Path)
 p.add_argument('--lean',default='lean');p.add_argument('--resume',action='store_true');p.add_argument('--plan-only',action='store_true');a=p.parse_args()
 z,b,d,o=[x.resolve() for x in (a.archive,a.baseline,a.delegations,a.destination)]
 src=Path(__file__).resolve().parent;day='20261208';steps=[]
 def cmd(f,*args):steps.append([sys.executable,str(src/f),*map(str,args)])
 def js(n):return o/(n+'.json')
 for n in ('displayed-labels','dates','term-corpus','numeric-intervals','application-cycles','quantity-equivalence','table-totals','enumerated-counts'):
  cmd(n+'.py',z,day,o)
 for n in ('conflicting-figures','condition-opposites','definition-column-links','definition-column-conflicts','prelaw-deadlines','redundant-alias','date-ranges'):
  cmd(n+'.py',z,day,js(n))
 cmd('definition-column-scope.py',z,js('definition-column-conflicts'),day,js('definition-column-scope'))
 cmd('delegation-check.py',z,d,day,o)
 cmd('semantic-scan.py',z);cmd('citation-scan.py',z);cmd('semantic-pack.py')
 cmd('cycles.py',o,o)
 cmd('structure-label-proofgen.py',z,day,o/'proof-structure')
 cmd('numeric-proofgen.py',js('numeric-interval-forms'),o/'proof-numeric')
 cmd('definition-column-scope-proof.py',js('definition-column-scope'),o/'proof-definition-scope')
 cmd('application-cycle-proof.py',o,o/'proof-application')
 cmd('delegation-proofgen.py',z,o,o/'proof-delegations')
 cmd('numerical-claims-proof.py',o,o/'NumericalClaims.lean')
 steps.append([a.lean,str(o/'NumericalClaims.lean')])
 cmd('date-range-proof.py',str(js('date-ranges'))+'.forms.json',o/'proof-dates',a.lean)
 for n in ('structure','numeric','definition-scope','application','delegations'):
  cmd('check-lean.py',o/('proof-'+n),'--jobs',4,'--lean',a.lean)
 if a.plan_only:
  print(json.dumps(steps,indent=2));return
 if o==b or b in o.parents:p.error('destination must not be inside baseline')
 h=hashlib.sha256()
 with z.open('rb') as f:
  for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
 if h.hexdigest()!='4f8bcec405f4fe9611eeefcc91a6884d4f442a0172f6d435fdb4aae603c28d15':p.error('wrong archive')
 if hashlib.sha256(d.read_bytes()).hexdigest()!='751263756ea72ab80e349d097dcb75746f2e009e256d362ce92f547802366bc2':p.error('wrong external delegation snapshot')
 o.mkdir(parents=True,exist_ok=a.resume)
 for n in ('law-audit.json','data-0.b64','data-1.b64','provisions.jsonl.gz'):
  if not (o/n).exists():(o/n).symlink_to(b/n)
 m={'status':'running','steps':[]}
 if a.resume:
  old=json.loads((o/'extra-execution.json').read_text())
  for prev,now in zip(old['steps'],steps):
   if prev['returncode']:break
   if prev['command']!=now:p.error('resume command mismatch')
   m['steps'].append(prev)
 def save():(o/'extra-execution.json').write_text(json.dumps(m,indent=2))
 save()
 for command in steps[len(m['steps']):]:
  t=time.monotonic()
  with (o/'extra-execution.log').open('a') as log:
   status=subprocess.run(command,cwd=o,stdout=log,stderr=subprocess.STDOUT).returncode
  m['steps'].append({'command':command,'returncode':status,'seconds':round(time.monotonic()-t,2)})
  if status:m['status']='failed';save();return status
  save()
 m['status']='executed';save();return 0
if __name__=='__main__':sys.exit(main())
