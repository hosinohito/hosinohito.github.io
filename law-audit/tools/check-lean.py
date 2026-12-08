"""Run all generated Lean files, fail if any proof fails; retain one log per failed batch."""
import argparse,subprocess,concurrent.futures,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('directory');p.add_argument('--lean',default='lean');p.add_argument('--jobs',type=int,default=4);args=p.parse_args()
d=Path(args.directory);files=sorted(d.glob('*.lean'))
if not files:raise SystemExit('No Lean files')
def run(f):
 x=subprocess.run([args.lean,str(f)],capture_output=True,text=True)
 return f.name,x.returncode,x.stdout+x.stderr
with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as e:res=list(e.map(run,files))
failures=[{'file':f,'error':t} for f,c,t in res if c!=0]
print(json.dumps({'files':len(files),'passed':len(files)-len(failures),'failures':failures},ensure_ascii=False))
raise SystemExit(bool(failures))
