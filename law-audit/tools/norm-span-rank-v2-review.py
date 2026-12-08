"""Held-out source review of condition span ranking, distinct from lattice coverage."""
import importlib.util,random,gzip,json,sys,zipfile,re
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-span-rank.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
GOLD=[[(1,3)],[(0,1)],[(0,1)],[(0,2)],[(1,2),(3,3)],[(0,1)],[(1,2)],[(1,2)],[(0,0),(1,3)],[(1,2),(3,3)],[(0,1)],[(0,1)]]
REGRESSION={2,7,10}
def run(z,source):
 safe=('129AC0000000089','417AC0000000086','408AC0000000109','322AC0000000132')
 old=json.load(open(sys.argv[4]))['rows'];key=lambda x:(x['law'],tuple(map(tuple,x['path'])),x['sentence']);exclude={key(x) for x in old}
 rows=[x for l in gzip.open(source,'rt') if (x:=json.loads(l))['law'] in safe and any(c['connector'] for c in x['lattice']['conditions']) and key(x) not in exclude]
 sample=random.Random(211).sample(rows,12);result=[]
 for i,(x,gold) in enumerate(zip(sample,GOLD)):
  k=x['law']+'_'+x['revision'];root=E.fromstring(z.read(k+'/'+k+'.xml'));a,p=x['path'];node=root.xpath('LawBody/MainProvision//Article[@Num=$a]/Paragraph[@Num=$p]/ParagraphSentence/Sentence[@Num=$s]',a=a[1],p=p[1],s=x['sentence'])
  r=x['lattice'];actual='、'.join(p['text'] for p in r['segments'])
  if len(node)!=1 or re.sub(r'\s+','',''.join(node[0].itertext())).removesuffix('。').replace('，','、')!=re.sub(r'\s+','',actual).replace('，','、'):raise ValueError('source mismatch')
  selected=set(m.choose(r));g=set(gold)
  result.append(dict(law=x['law'],revision=x['revision'],path=x['path'],sentence=x['sentence'],sampleClass='regression' if i in REGRESSION else 'holdout',gold=gold,selected=sorted(selected),matches=len(g&selected),exact=g==selected))
 def summary(rs):return {'rows':len(rs),'gold':sum(len(x['gold']) for x in rs),'selected':sum(len(x['selected']) for x in rs),'matches':sum(x['matches'] for x in rs),'exactRows':sum(x['exact'] for x in rs)}
 return {'all':summary(result),'holdout':summary([x for x in result if x['sampleClass']=='holdout']),'rows':result,'note':'Small fixed random sample of linked civil rules, not a general accuracy estimate.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['all'],r['holdout'])
