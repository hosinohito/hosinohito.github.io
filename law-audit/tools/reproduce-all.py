"""Single entry for the frozen law-audit machine pipeline and saved reading records."""
import argparse,json,subprocess,sys,time
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for x in ('archive','references','delegations','records','fixtures','destination'):p.add_argument(x,type=Path)
 p.add_argument('--lean',default='lean');p.add_argument('--plan-only',action='store_true');a=p.parse_args()
 z,ref,d,r,f,o=[x.resolve() for x in (a.archive,a.references,a.delegations,a.records,a.fixtures,a.destination)]
 s=Path(__file__).resolve().parent;b=o/'baseline';i=o/'integrated';x=o/'mechanical-extra';l=o/'legacy-proofs'
 commands=[
 ['reproduce-baseline.py',z,ref,r,b],
 ['reproduce-integrated.py',z,b,r,f,i,'--lean',a.lean],
 ['reproduce-mechanical-extra.py',z,b,d,x,'--lean',a.lean],
 ['reproduce-legacy-proofs.py',z,b,i,l,'--lean',a.lean]]
 commands=[[sys.executable,str(s/k),*map(str,args)] for k,*args in commands]
 if a.plan_only:print(json.dumps(commands,indent=2));return
 if any(o==p or p in o.parents for p in (r,f)):p.error('destination must be separate from input records')
 o.mkdir(parents=True,exist_ok=False);m={'status':'running','phases':[]}
 def save():(o/'all-execution.json').write_text(json.dumps(m,indent=2))
 save()
 for code in commands:
  start=time.monotonic()
  ret=subprocess.run(code).returncode
  m['phases'].append({'command':code,'returncode':ret,'seconds':round(time.monotonic()-start,2)})
  if ret:m['status']='failed';save();return ret
  save()
 m['status']='executed';save()
 return 0
if __name__=='__main__':sys.exit(main())
