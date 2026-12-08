import gzip,importlib.util,json,tempfile
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('merge-citation-ledgers.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 def f(n,rows):
  p=Path(d)/n
  with gzip.open(p,'wt') as o:
   for r in rows:o.write(json.dumps(r)+'\n')
  return p
 def row(start,end,ev):return dict(sourceId='a',offset=start,end=end,reference='q'*(end-start),evidence=ev)
 def e(f,target):return dict(family=f,targetLaw='B',target=[target])
 a=f('a',[row(0,2,[e('canonical-typed','1')])])
 b=f('b',[row(0,2,e('joubun-local-verified','2')),row(0,2,e('joubun-local-verified','2')),row(0,3,e('joubun-local-verified','1')),row(3,5,e('alias-refs-verified','3'))])
 out=Path(d)/'out';c=m.run(a,b,out)['counts']
 assert c['overlapping-target-agreement']==1 and c['overlapping-target-different']==2
 assert c['unique-reference-spans']==3 and c['existing-span-evidence']==2 and c['evidence-records']==5
 print('PASS')
