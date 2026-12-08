"""Freeze existing parsers before comparing to an independent Japanese law formalization.
All selected source sentences retained, including unclassified ones.
"""
import json,zipfile,sys,importlib.util,hashlib,re
from pathlib import Path
from lxml import etree as E
def mod(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
l=mod('norm-span-lattice-v2');rank=mod('norm-span-rank');t=mod('norm-terminal');o=mod('norm-outer-effects')
LID='334AC0000000141';REV='20261001_507AC0000000074';ARTS=['11','11_2','20','26','27','28']
def run(z):
 k=LID+'_'+REV;root=E.fromstring(z.read(k+'/'+k+'.xml'));out=[]
 for a in ARTS:
  nodes=root.xpath('LawBody/MainProvision//Article[@Num=$n]',n=a)
  assert len(nodes)==1
  for s in nodes[0].iter('Sentence'):
   if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in s.iterancestors()):continue
   q=re.sub(r'\s+','',''.join(s.itertext()));path=[(x.tag,x.get('Num')) for x in reversed(list(s.iterancestors())) if x.tag in ('Article','Paragraph','Item') or x.tag.startswith('Subitem') and x.get('Num')]
   x=l.lattice(q);out.append({'article':a,'path':path,'sentence':s.get('Num'),'quote':q,'sha256':hashlib.sha256(q.encode()).hexdigest(),'terminal':t.parse(q),'outerFallback':o.parse(q),'rankedConditions':rank.choose(x) if x else None})
 return {'law':LID,'revision':REV,'selectedArticles':ARTS,'records':out,'note':'Frozen before consulting detailed external model; surface classifications, not semantic formulas.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(len(r['records']),sum(x['terminal'] is not None or x['outerFallback'] is not None for x in r['records']))
