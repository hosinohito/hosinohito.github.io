import gzip,importlib.util,json,tempfile
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('canonical-reference-join.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 def f(n,rows):
  p=Path(d)/n
  with gzip.open(p,'wt') as o:
   for r in rows:o.write(json.dumps(r)+'\n')
  return p
 def item(s,l,scope,path):return dict(sourceId=s,law=l,xmlPath='/Law/LawBody/'+scope+'/Article/Paragraph/Sentence',path=path,textHash='h')
 p=[['Article','1'],['Paragraph','1']]
 inv=f('inv',[item('a','A','MainProvision',p),item('b','B','MainProvision',p),item('c','B','SupplProvision',p),item('d','B','MainProvision',p+[['Item','1']])])
 def ref(s,h,status):return dict(sourceId=s,textHash=h,sourceLaw='A',targetLaw='B',targetPath=['1','1'],kind='exact-name',status=status)
 refs=f('refs',[ref('a','h','exists'),ref('a','h','absent'),ref('a','bad','exists'),ref('none','h','exists')])
 out=Path(d)/'out';r=m.run(inv,refs,out)['counts'];a=list(m.lines(out))
 assert r['source-linked']==2 and r['source-hash-mismatch']==1 and r['source-not-rule-candidate']==1
 assert a[0]['targetRuleCandidates']==['b','d'] and a[1]['targetRuleCandidates']==[]
print('PASS')
