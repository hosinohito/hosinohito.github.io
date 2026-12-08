import gzip,importlib.util,json,tempfile
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('rule-reference-links.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
with tempfile.TemporaryDirectory() as d:
 def f(n,rows):
  p=Path(d)/n
  with gzip.open(p,'wt') as o:
   for r in rows:o.write(json.dumps(r)+'\n')
  return p
 p=[['Article','1'],['Paragraph','1']]
 def item(n,scope,txt):return dict(sourceId=n,law='A',revision='R',scopeIndex=scope,path=p,textHash=m.digest(txt))
 inv=f('inv',[item('a',1,'exact'),item('b',1,'duplicate'),item('c',2,'duplicate')])
 typed=f('typed',[['A',['1','1'],'B',['2'],'exact-name','exists','ref',t] for t in ['exact','duplicate','trunc']])
 ctx=f('ctx',[dict(law='A',revision='R',scopeIndex=sc,path=p,quote='duplicate',target=p,reference='前項',status='resolved') for sc in [2,3]])
 out=Path(d)/'out';counts=m.link(inv,typed,[ctx],out)['counts']
 assert counts['external-linked-source']==1 and counts['external-ambiguous-candidate']==1 and counts['external-no-exact-candidate']==1
 assert counts['context-linked-source']==1 and counts['context-no-exact-candidate']==1
 assert [r['sourceId'] for r in m.rows(out)]==['a','c']
print('PASS')
