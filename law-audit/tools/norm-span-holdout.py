"""Fixed 16-record manual condition boundary annotations, independent from lattice output.
Other semantic qualifiers and agent labels are not implied by these boundary annotations.
"""
import importlib.util,random,gzip,json,sys,zipfile,re
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-span-lattice.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
# Inclusive zero-based top-level spans; additional context/recipient/time not classified as conditional anchor unless part of explicit condition.
GOLD=[[(1,1)],[(1,1),(2,2)],[(0,0)],[(0,0)],[(1,1)],[(3,3)],[(1,1)],[(0,0)],[(0,0),(1,1)],[(0,0)],[(1,1)],[(1,1)],[(0,0),(2,3)],[(0,0)],[(0,1)],[(1,1),(2,2)]]
def run(z,src):
 rows=[x for l in gzip.open(src,'rt') if (x:=json.loads(l))['title'] in ('商法','会社法','民事執行法','民事保全法') and x['conditions'] and x['scope']=='MainProvision']
 sample=random.Random(81).sample(rows,16);results=[]
 for x,gold in zip(sample,GOLD):
  k=x['law']+'_'+x['revision'];root=E.fromstring(z.read(k+'/'+k+'.xml'));a,p=x['path'];node=root.xpath('LawBody/MainProvision//Article[@Num=$a]/Paragraph[@Num=$p]/ParagraphSentence/Sentence[@Num=$s]',a=a[1],p=p[1],s=x['sentence'])
  if len(node)!=1 or re.sub(r'\s+','',''.join(node[0].itertext()))!=re.sub(r'\s+','',x['quote']):raise ValueError('source mismatch')
  r=m.lattice(x['quote']);options={(i,c['endSegment']) for c in r['conditions'] for i in c['startSegments']}
  old=set(x['conditions'])
  # Compare old exact condition strings with manually marked spans and lattice recall.
  expected=[(a,b,m.span(r,a,b)) for a,b in gold]
  q=x['quote'].strip().removesuffix('。')
  oldhits=sum(q[i:j] in old for a,b,(i,j) in expected)
  hits=sum((a,b) in options for a,b,_ in expected)
  results.append(dict(law=x['law'],revision=x['revision'],path=x['path'],sentence=x['sentence'],gold=gold,oldHits=oldhits,latticeHits=hits,latticeChoices=len(options),missing=[(a,b) for a,b,_ in expected if (a,b) not in options]))
 return {'sampleSeed':81,'sampleSize':len(results),'goldSpans':sum(len(x['gold']) for x in results),'v2ExactHits':sum(x['oldHits'] for x in results),'latticeCoverage':sum(x['latticeHits'] for x in results),'choices':sum(x['latticeChoices'] for x in results),'results':results,'note':'Small seeded sample of four civil/commercial laws among v2 condition records. Coverage is not exact semantic accuracy.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print({k:v for k,v in r.items() if k!='results'})
