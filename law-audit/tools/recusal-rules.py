"""Independent reading of four civil procedure provisions; model only the quoted grounds.
Facts have a defined meaning within each law, not across different procedures.
"""
import importlib.util,itertools,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('rule-model.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
cases=[
 ('423AC0000000051','20260624_508AC0000000046','12','非訟事件手続法'),
 ('423AC0000000052','20260624_508AC0000000045','11','家事事件手続法'),
 ('425AC0000000048','20260624_508AC0000000046','39','国際的な子の奪取の民事上の側面に関する条約の実施に関する法律'),
 ('408AC0000000109','20260624_508AC0000000046','24','民事訴訟法')]
# Reader A: the impediment to recusal arises from prior qualifying statement, with two defeaters.
# Reader B: decision tree, independently transcribed as priority and effects.
rules=(
 m.Rule('general','1項',(('fairness_ground',True),),'recusal','available'),
 m.Rule('bar','2項本文',(('qualifying_statement',True),),'recusal','barred',1),
 m.Rule('unknown','2項ただし書',(('qualifying_statement',True),('known_at_statement',False),('fairness_ground',True)),'recusal','available',2),
 m.Rule('later','2項ただし書',(('qualifying_statement',True),('later_ground',True),('fairness_ground',True)),'recusal','available',2),
 # Exception negates the bar, not the requirement of a ground; absent ground yields no determination.
 m.Rule('unknown_no_ground','2項ただし書',(('qualifying_statement',True),('known_at_statement',False),('fairness_ground',False)),'recusal','no-ground',2),
 m.Rule('later_no_ground','2項ただし書',(('qualifying_statement',True),('later_ground',True),('fairness_ground',False)),'recusal','no-ground',2),
)
def direct(f):
 if f['qualifying_statement'] and f['known_at_statement'] and not f['later_ground']:return 'barred'
 return 'available' if f['fairness_ground'] else 'no-ground'
def evaluated(f):
 x=m.evaluate(rules,f)['recusal']['possible'];assert len(x)==1 and len(x[0])<=1
 return x[0][0] if x[0] else 'no-ground'
def verify(z):
 result=[]
 for lid,rev,art,title in cases:
  k=lid+'_'+rev;root=E.fromstring(z.read(k+'/'+k+'.xml'))
  if root.findtext('LawBody/LawTitle')!=title:raise ValueError('title mismatch')
  a=root.xpath('LawBody/MainProvision//Article[@Num="'+art+'"]')
  if len(a)!=1:raise ValueError('article ambiguous')
  sentences=[(p.get('Num'),s.get('Function'),re.sub(r'\s+','',''.join(s.itertext()))) for p in a[0].findall('Paragraph') for s in p.findall('ParagraphSentence/Sentence')]
  if len(sentences)!=3 or [x[0] for x in sentences]!=['1','2','2']:raise ValueError('unexpected paragraph structure')
  if not sentences[0][2].endswith('その裁判官を忌避することができる。') or not sentences[1][2].endswith('その裁判官を忌避することができない。') or not all(x in sentences[2][2] for x in ('知らなかったとき','その後に生じたとき','この限りでない')):raise ValueError('unexpected clause')
  outcomes=[]
  for vals in itertools.product((False,True),repeat=4):
   f=dict(zip(('fairness_ground','qualifying_statement','known_at_statement','later_ground'),vals));a,b=direct(f),evaluated(f)
   if a!=b:raise ValueError((f,a,b))
   outcomes.append({'facts':f,'effect':a})
  result.append(dict(law=lid,revision=rev,title=title,article=art,source=f'https://laws.e-gov.go.jp/law/{lid}/{rev}',cases=len(outcomes),
    predicateScope={'fairness_ground':'fairness ground specific to procedure','qualifying_statement':'prior statement as specified in paragraph 2','known_at_statement':'knowledge when statement was made','later_ground':'ground arose after statement'},outcomes=outcomes))
 return {'results':result,'worlds':sum(x['cases'] for x in result),'note':'Two independently structured manual models, same human/agent reading; no independent legal reviewer. Unrelated grounds and procedural conditions excluded.'}
if __name__=='__main__':
 r=verify(zipfile.ZipFile(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['worlds'])
