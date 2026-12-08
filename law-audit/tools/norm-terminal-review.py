"""Seeded safe civil-law source review of terminal categories and semantic subtypes."""
import json,gzip,random,collections,zipfile,re,sys,importlib.util
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-terminal.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
LABELS=['definition','definition','definition','duty','duty','duty','effect','effect','effect','exemption','exemption','exemption','right','right','right']
DETAIL=['explicit-definition','item-inherited-term','item-inherited-term','strict-duty','strict-duty','strict-duty','legal-fiction','incorporation-by-reference','presumption','exemption','exemption','exemption','use-right','priority-right','acquisition-of-right']
def run(z,src):
 keys=[('129AC0000000089', (('Article', '85'), ('Paragraph', '1')), '1'), ('417AC0000000086', (('Article', '2'), ('Paragraph', '1'), ('Item', '26')), '1'), ('417AC0000000086', (('Article', '2'), ('Paragraph', '1'), ('Item', '4_2')), '1'), ('417AC0000000086', (('Article', '252'), ('Paragraph', '1')), '1'), ('408AC0000000109', (('Article', '19'), ('Paragraph', '1')), '1'), ('417AC0000000086', (('Article', '816_2'), ('Paragraph', '1')), '1'), ('129AC0000000089', (('Article', '121'), ('Paragraph', '1')), '1'), ('129AC0000000089', (('Article', '512'), ('Paragraph', '2'), ('Item', '1')), '1'), ('129AC0000000089', (('Article', '420'), ('Paragraph', '3')), '1'), ('417AC0000000086', (('Article', '708'), ('Paragraph', '1')), '1'), ('417AC0000000086', (('Article', '206_2'), ('Paragraph', '3')), '1'), ('408AC0000000109', (('Article', '109_4'), ('Paragraph', '1')), '2'), ('129AC0000000089', (('Article', '265'), ('Paragraph', '1')), '1'), ('417AC0000000086', (('Article', '741'), ('Paragraph', '3')), '1'), ('129AC0000000089', (('Article', '192'), ('Paragraph', '1')), '1')]
 found={}
 for line in gzip.open(src,'rt'):
  r=json.loads(line);k=(r['law'],tuple(map(tuple,r['path'])),r['sentenceNum'])
  if k in keys and r['scope']=='MainProvision' and m.parse(r['quote']):found[k]=r
 sample=[found[k] for k in keys]
 result=[]
 for r,label,detail in zip(sample,LABELS,DETAIL):
  k=r['law']+'_'+r['revision'];root=E.fromstring(z.read(k+'/'+k+'.xml'));p=r['path'];node=root.find('LawBody/MainProvision')
  for tag,num in p:
   choices=node.xpath('.//Article[@Num=$n]',n=num) if tag=='Article' else node.xpath('./'+tag+'[@Num=$n]',n=num)
   if len(choices)!=1:raise ValueError('path ambiguity')
   node=choices[0]
  hits=[x for x in node.xpath('./'+node.tag+'Sentence//Sentence[@Num=$n]',n=r['sentenceNum']) if re.sub(r'\s+','',''.join(x.itertext()))==re.sub(r'\s+','',r['quote'])]
  if len(hits)!=1:raise ValueError(('original mismatch',r['law'],p,r['sentenceNum'],len(hits)))
  actual=m.parse(r['quote']);result.append({'law':r['law'],'revision':r['revision'],'path':p,'sentence':r['sentenceNum'],'terminal':actual['type'],'humanLabel':label,'detail':detail,'match':actual['type']==label})
 return {'seed':31,'sample':len(result),'matches':sum(x['match'] for x in result),'rows':result,'note':'Stratified purpose sample of three civil/commercial laws; validates broad terminal type only, not conditions or coverage.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['sample'],r['matches'])
