"""Compare references to a central law before/after staged amendments.
Targets are explicit full-title references, not semantic identity assertions.
"""
import collections,importlib.util,json,re,sys,zipfile
from lxml import etree as E
from pathlib import Path
s=importlib.util.spec_from_file_location('b',Path(__file__).with_name('amendment-batch.py'));b=importlib.util.module_from_spec(s);s.loader.exec_module(b)
J=b.u.r.J
rx=re.compile(r'金融商品取引法(?:（昭和二十三年法律第二十五号）)?(第['+J+r']+条(?:の['+J+r']+)*(?:第['+J+r']+項)?(?:第['+J+r']+号(?:の['+J+r']+)*)?)')
def references(text,labels):
 for m in rx.finditer(text):
  if m.start() and text[m.start()-1] in '旧新':continue
  if text[m.end():].startswith(('から','まで','及び第','又は第','若しくは第','のうち')):continue
  try:p=b.u.r.resolve(m[1],())
  except ValueError:continue
  suffix=text[m.end():m.end()+1]
  if suffix in 'イロハニホヘトチリヌルヲワカヨタレソツネナラムウヰノオクヤマケフコエテアサキユメミシヱヒモセス' and suffix:
   key=(p,suffix)
   if key not in labels:continue
   p=labels[key]
  yield p
def index(state):
 return {k[1]:v for k,v in state.items() if k[0][0]=='MainProvision' and len(v)==1}
def labels(z,lid,rev):
 key=lid+'_'+rev;root=E.fromstring(z.read(key+'/'+key+'.xml'));out=collections.defaultdict(list)
 for child in root.xpath('LawBody/MainProvision//Item/Subitem1'):
  parents=[x for x in reversed(list(child.iterancestors())) if x.tag in ('Article','Paragraph','Item')]
  if len(parents)!=3:continue
  p=tuple((x.tag,x.get('Num')) for x in parents);name=child.findtext('Subitem1Title')
  if name:out[(p,name)].append(p+(('Subitem1',child.get('Num')),))
 return {k:v[0] for k,v in out.items() if len(v)==1}
def assess(before,after,oldtarget,newtarget,oldlabels={},newlabels={}):
 x,y=index(before),index(after);u,v=index(oldtarget),index(newtarget);c=collections.Counter();rows=[]
 for site in x.keys()|y.keys():
  old=collections.Counter(references(x.get(site,[''])[0],oldlabels));new=collections.Counter(references(y.get(site,[''])[0],newlabels))
  for p in old.keys()|new.keys():
   c['beforeReferences']+=old[p];c['afterReferences']+=new[p]
   if old[p]==new[p] and u.get(p)==v.get(p):continue
   status=('removed-reference' if not new[p] else 'new-reference' if not old[p] else 'retained-reference')
   target=('absent-both' if p not in u and p not in v else 'newly-absent' if p not in v else 'newly-present' if p not in u else 'text-changed' if u[p]!=v[p] else 'same-own-text')
   c[status]+=1;c[target]+=1
   rows.append(dict(sourcePath=site,targetPath=p,beforeCount=old[p],afterCount=new[p],sourceChange=status,targetChange=target))
 return dict(counts=c,rows=sorted(rows,key=lambda r:(r['sourcePath'],r['targetPath'])))
def run(z,m):
 central='323AC0000000025';title='金融商品取引法';before=b.read(z,central,'20270331_508AC0000000064',title);after=b.read(z,central,'20270401_508AC0000000064',title)
 output=[]
 for x in m['targets']:
  lid=x['lawId'];a=b.read(z,lid,x['before'],x['title']);c=b.read(z,lid,x['after'],x['title']);result=assess(a,c,before,after,labels(z,central,'20270331_508AC0000000064'),labels(z,central,'20270401_508AC0000000064'));result.update(lawId=lid,title=x['title']);output.append(result)
 return {'centralLaw':central,'centralBefore':'20270331_508AC0000000064','centralAfter':'20270401_508AC0000000064','results':output}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),json.load(open(sys.argv[2])));Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print([(x['title'],x['counts']) for x in r['results']])
