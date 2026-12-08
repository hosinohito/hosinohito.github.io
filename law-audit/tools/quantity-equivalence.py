"""Rational comparison of directly adjacent quantity equivalents with different units."""
import collections,csv,io,json,re,sys,zipfile,importlib.util
from fractions import Fraction
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('n',Path(__file__).with_name('numeric-intervals.py'));n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
units=dict(n.units)
units.update({'ミリリットル':('volume',1),'リットル':('volume',1000),'キロリットル':('volume',1000000),'立方センチメートル':('volume',1),'立方メートル':('volume',1000000),'ヘクタール':('area',100000000),'インチ':('length',Fraction(127,5)),'フィート':('length',Fraction(1524,5)),'トン':('mass',1000000000)})
U='|'.join(map(re.escape,sorted(units,key=len,reverse=True)))
RX=re.compile(r'('+n.N+r')('+U+r')(?:[（(]('+n.N+r')('+U+r')[）)]|(?:すなわち|即ち)('+n.N+r')('+U+r'))')
def scan(q):
 for m in RX.finditer(q):
  a,ua,b,ub,c,uc=m.groups();b,ub=(b,ub) if b else (c,uc)
  if ua==ub or units[ua][0]!=units[ub][0]:continue
  if q[:m.start()].count('「')>q[:m.start()].count('」'):continue
  try:x=n.rational(a)*units[ua][1];y=n.rational(b)*units[ub][1]
  except (ValueError,TypeError):continue
  yield {'literal':m[0],'dimension':units[ua][0],'left':[x.numerator,x.denominator],'right':[y.numerator,y.denominator],'equal':x==y,'explicitEquivalence':bool(c)}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for file in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',file)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,file)
 counts=collections.Counter();found=[]
 for lid,(d,v,file) in sorted(chosen.items()):
  root=E.fromstring(z.read(file),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  body=root.find('LawBody')
  for si,scope in enumerate(body):
   if scope.tag not in ('MainProvision','SupplProvision','AppdxTable','Appdx'):continue
   for e in scope.iter('Sentence'):
    if any(n.r.excluded(x) for x in (e,*e.iterancestors())):continue
    q=re.sub(r'\s+','', ''.join(e.itertext()))
    for row in scan(q):
     path=[(x.tag,x.get('Num')) for x in reversed(list(e.iterancestors())) if x.tag in n.r.TAGS or x.tag in ('TableStruct','TableRow','TableColumn')]
     row.update(law=lid,revision=d+'_'+v,path=path,scope=scope.tag,scopeIndex=si,xmlPath=e.getroottree().getpath(e),quote=q)
     counts['equal' if row['equal'] else 'different']+=1;found.append(row)
 result={'asOf':day,'laws':len(chosen),'counts':counts,'candidates':found}
 (out/'quantity-equivalence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts)
if __name__=='__main__':main()
