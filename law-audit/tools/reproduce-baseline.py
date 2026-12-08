"""Regenerate the baseline intermediates used by reproduce-integrated.py."""
import argparse, hashlib, json, subprocess, sys, time
from pathlib import Path
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(4*1024*1024),b''):h.update(x)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('archive',type=Path);p.add_argument('references',type=Path)
 p.add_argument('records',type=Path);p.add_argument('destination',type=Path)
 p.add_argument('--plan-only',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args()
 z,refs,r,o=[x.resolve() for x in [a.archive,a.references,a.records,a.destination]]
 src=Path(__file__).resolve().parent
 audit=src/'audit.py' if (src/'audit.py').exists() else src.parent/'audit.py'
 day='20261208';steps=[]
 def add(path,*args):
  script=src/path
  steps.append([sys.executable,str(script),*map(str,args)])
 def gz(n):return o/(n+'.jsonl.gz')
 def js(n):return o/(n+'.json')
 add(audit,z,day)
 for n in ('structure','resolve','norms','norm-v2','relative-refs','annex-refs','range-refs','context-refs','context-compound-refs','resolve-canonical'):
  add(n+'.py',z,day,o)
 add('compare-joubun.py',o,z,refs,day)
 add('compare-joubun-local.py',o,z,refs,day)
 add('alias-reference-check.py',z,refs,day,o/'law-audit.json',o)
 add('integrated-rule-inventory.py',z,day,gz('norms'),gz('norm-v2'),gz('integrated-rule-inventory'),js('integrated-rule-inventory'))
 add('typed-ir-provenance.py',z,r/'pension-typed-ir.json',gz('integrated-rule-inventory'),js('typed-ir-provenance'))
 add('rule-context-edges.py',z,day,gz('integrated-rule-inventory'),gz('rule-context-edges'),js('typed-ir-provenance'),js('rule-context-edges'))
 add('norm-span-lattice-v2.py',gz('norm-v2'),gz('norm-span-lattice-v2'),js('norm-span-lattice-v2-summary'))
 if a.plan_only:
  print(json.dumps(steps,indent=2));return
 if o==r or r in o.parents:p.error('destination must be separate from input records')
 if digest(z)!='4f8bcec405f4fe9611eeefcc91a6884d4f442a0172f6d435fdb4aae603c28d15':p.error('wrong archive')
 if digest(refs)!='b1a63a9144dc5d7d1149e5f3e894714831572e2f6f395b462b6b41068a08cddf':p.error('wrong reference snapshot')
 o.mkdir(parents=True,exist_ok=a.resume)
 manifest={'status':'running','steps':[]}
 if a.resume:
  for prev,planned in zip(json.loads((o/'baseline-execution.json').read_text())['steps'],steps):
   if prev['returncode']:break
   if prev['command']!=planned:p.error('resume command mismatch')
   manifest['steps'].append(prev)
 def save():(o/'baseline-execution.json').write_text(json.dumps(manifest,indent=2))
 save()
 for command in steps[len(manifest['steps']):]:
  t=time.monotonic()
  with (o/'baseline-execution.log').open('a') as log:
   status=subprocess.run(command,cwd=o,stdout=log,stderr=subprocess.STDOUT).returncode
  manifest['steps'].append({'command':command,'returncode':status,'seconds':round(time.monotonic()-t,2)})
  if status:manifest['status']='failed';save();return status
  save()
 manifest['status']='executed';save();return 0
if __name__=='__main__':sys.exit(main())
