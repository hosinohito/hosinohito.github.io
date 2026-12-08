"""Exact rational interval checks on adjacent explicit quantity bounds.
The same quantity and conjunction are hypotheses from adjacent syntax.
"""
import collections,csv,gzip,importlib.util,io,json,re,sys,zipfile
from fractions import Fraction
from pathlib import Path
from lxml import etree as E
sp=importlib.util.spec_from_file_location('rk',Path(__file__).with_name('relative-refs.py'));r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
sp=importlib.util.spec_from_file_location('num',Path(__file__).with_name('annex-refs.py'));n=importlib.util.module_from_spec(sp);sp.loader.exec_module(n)
J=n.J
units={'円':('money',1),'万円':('money',10000),'億円':('money',100000000),'人':('people',1),'日':('days',1),'年':('years',1),'月':('months',1),'時間':('time',3600),'分':('time',60),'秒':('time',1),'パーセント':('percent',1),'％':('percent',1),'%':('percent',1),'メートル':('length',1000),'センチメートル':('length',10),'ミリメートル':('length',1),'キロメートル':('length',1000000),'平方メートル':('area',10000),'平方センチメートル':('area',1),'グラム':('mass',1000),'キログラム':('mass',1000000),'ミリグラム':('mass',1),'歳':('age',1),'度':('degree',1)}
u='|'.join(map(re.escape,sorted(units,key=len,reverse=True)))
N=r'['+J+r']+(?:[・．.点]['+J+r']+)?'
bound=r'('+N+r')('+u+r')(以上|以下|未満|を超え(?:る)?|を下回(?:る)?)'
rx=re.compile(bound+r'(であつて|であって|かつ|及び|並びに)?'+bound)
def rational(s):
 p=re.split('[・．.点]',s);a=Fraction(n.num(p[0]))
 if len(p)==2:
  digits=p[1].translate(str.maketrans('〇零一二三四五六七八九０１２３４５６７８９','001234567890123456789'))
  if not digits.isdecimal():raise ValueError('ambiguous decimal')
  a+=Fraction(int(digits),10**len(digits))
 return a
def pairs(q):
 for m in rx.finditer(q):
  a,ua,oa,link,b,ub,ob=m.groups()
  prefix=q[:m.start()]
  if prefix.count('「')>prefix.count('」') or prefix.count('『')>prefix.count('』'):continue
  if prefix and prefix[-1] in '−-－':continue
  if link in ('及び','並びに') and ('それぞれ' in prefix or '各々' in prefix):continue
  da,fa=units[ua];db,fb=units[ub]
  if da!=db:continue
  try:aa=rational(a)*fa;bb=rational(b)*fb
  except (ValueError,TypeError):continue
  lower1=oa=='以上' or oa.startswith('を超え');lower2=ob=='以上' or ob.startswith('を超え')
  if lower1==lower2:continue
  if not lower1 and link not in ('であつて','であって','かつ'):continue
  low,high=(aa,bb) if lower1 else (bb,aa)
  ls,hs=(oa,ob) if lower1 else (ob,oa)
  strict=ls!='以上' or hs!='以下';empty=low>high or (low==high and strict)
  yield {'range':m[0],'dimension':da,'lower':[low.numerator,low.denominator],'upper':[high.numerator,high.denominator],'lowerOpen':ls!='以上','upperOpen':hs!='以下','empty':empty,'connector':link or 'adjacent','position':m.start(),'reverse':not lower1,'differentUnits':ua!=ub}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(x['法令ID'],x['本文URL'].rsplit('/',1)[-1]) for x in rows if x.get('未施行')};chosen={}
 for name in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 c=collections.Counter();forms=set();examples=[]
 with gzip.open(out/'numeric-intervals.jsonl.gz','wt') as f:
  for lid,(d,v,name) in sorted(chosen.items()):
   root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for si,scope in enumerate(root.find('LawBody')):
    if scope.tag not in ('MainProvision','SupplProvision'):continue
    for e,path,chain in r.walk(scope):
     q=re.sub(r'\s+','', ''.join(e.itertext()))
     for x in pairs(q):
      c['ranges']+=1;c['empty']+=x['empty'];c['reverse']+=x['reverse'];c['differentUnits']+=x['differentUnits'];c['decimal']+=any(ch in x['range'] for ch in '・．.点')
      k=tuple(x['lower']+x['upper']+[int(x['lowerOpen']),int(x['upperOpen']),int(x['empty'])]);forms.add(k)
      x.update(law=lid,path=path,scope=scope.tag,scopeIndex=si,revision=d+'_'+v)
      f.write(json.dumps(x,ensure_ascii=False)+'\n')
      if x['empty'] and len(examples)<50:examples.append({**x,'quote':q})
 result={'asOf':day,'laws':len(chosen),'counts':c,'forms':len(forms),'emptyCandidates':examples}
 (out/'numeric-intervals-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
 (out/'numeric-interval-forms.json').write_text(json.dumps(sorted(forms)))
 print(result['counts'],len(forms))
if __name__=='__main__':main()
