"""Regenerate the reference-family proofs and real-input mutation controls."""
import argparse,json,subprocess,sys,time
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for x in ('archive','baseline','integrated','destination'):p.add_argument(x,type=Path)
 p.add_argument('--lean',default='lean');p.add_argument('--plan-only',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args()
 z,b,i,o=[x.resolve() for x in (a.archive,a.baseline,a.integrated,a.destination)]
 s=Path(__file__).resolve().parent;cmds=[]
 def cmd(f,*args):cmds.append([sys.executable,str(s/f),*map(str,args)])
 def path(n):return o/('proof-'+n)
 cmd('proofgen.py',b,path('main'))
 cmd('relative-proofgen.py',b,path('relative'))
 cmd('relative-adjacency.py',b,path('adjacency'))
 cmd('annex-proofgen.py',z,b,path('annex'))
 cmd('range-proofgen.py',b,path('range'))
 cmd('joubun-proofgen.py',b,path('comparison'))
 cmd('joubun-proofgen.py',b,path('local'),'joubun-local-verified.jsonl.gz')
 cmd('joubun-supp-proofgen.py',b,path('supplementary'))
 cmd('alias-proofgen.py',z,b/'alias-refs-verified.jsonl.gz',path('alias'))
 cmd('context-compound-proof.py',o,path('compound'))
 cmd('relative-proofgen.py',o,path('relative-group'),'relative-group-refs.jsonl.gz')
 for n in ('main','relative','adjacency','annex','range','comparison','local','supplementary','alias','compound','relative-group'):
  cmd('check-lean.py',path(n),'--jobs',4,'--lean',a.lean)
 cmd('reference-proof-mutations.py',i/'unified-proof',a.lean,o/'reference-mutations')
 cmd('deletion-proof-mutations.py',i/'deletion-proof',a.lean,o/'deletion-mutations')
 if a.plan_only:print(json.dumps(cmds,indent=2));return
 if o in (b,i) or b in o.parents or i in o.parents:p.error('destination must be separate')
 o.mkdir(parents=True,exist_ok=a.resume)
 for base,name in ((b,'provisions.jsonl.gz'),(b,'context-compound-refs.jsonl.gz'),(i,'relative-group-refs.jsonl.gz')):
  if not (o/name).exists():(o/name).symlink_to(base/name)
 m={'status':'running','steps':[]}
 if a.resume:
  for old,new in zip(json.loads((o/'legacy-execution.json').read_text())['steps'],cmds):
   if old['returncode']:break
   if old['command']!=new:p.error('resume command mismatch')
   m['steps'].append(old)
 def save():(o/'legacy-execution.json').write_text(json.dumps(m,indent=2))
 save()
 for command in cmds[len(m['steps']):]:
  t=time.monotonic()
  with (o/'legacy-execution.log').open('a') as log:
   code=subprocess.run(command,cwd=o,stdout=log,stderr=subprocess.STDOUT).returncode
  m['steps'].append({'command':command,'returncode':code,'seconds':round(time.monotonic()-t,2)})
  if code:m['status']='failed';save();return code
  save()
 m['status']='executed';save();return 0
if __name__=='__main__':sys.exit(main())
