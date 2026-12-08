"""Screen explicit future-obligation deadlines that predate law promulgation.
For amendment supplements use exact amendment-law date when found, otherwise a conservative year lower bound.
Historical/retroactive provisions and quotations are not automatically errors.
"""
import collections,csv,datetime as dt,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
D={c:i for i,c in enumerate('〇一二三四五六七八九')};D['零']=0
C='元〇零一二三四五六七八九十百０-９0-9'
BASE={'明治':1867,'大正':1911,'昭和':1925,'平成':1988,'令和':2018}
bounds={'明治':(dt.date(1868,1,25),dt.date(1912,7,29)),'大正':(dt.date(1912,7,30),dt.date(1926,12,24)),'昭和':(dt.date(1926,12,25),dt.date(1989,1,7)),'平成':(dt.date(1989,1,8),dt.date(2019,4,30)),'令和':(dt.date(2019,5,1),dt.date.max)}
RX=re.compile(r'(明治|大正|昭和|平成|令和)(['+C+r']+)年(['+C+r']+)月(['+C+r']+)日')
YR=re.compile(r'^(明治|大正|昭和|平成|令和)(['+C+r']+)年')
def num(s):
 if s=='元':return 1
 s=s.translate(str.maketrans('０１２３４５６７８９','0123456789'))
 if s.isdecimal():return int(s)
 if all(c in D for c in s):return int(''.join(str(D[c]) for c in s))
 t=v=0
 for c in s:
  if c in D:v=D[c]
  elif c in '十百':t+=(v or 1)*{'十':10,'百':100}[c];v=0
  else:raise ValueError(s)
 return t+v
def date(s):
 m=RX.search(s)
 if not m:return None
 e,y,mo,d=m.groups()
 try:
  x=dt.date(BASE[e]+num(y),num(mo),num(d))
  return x if bounds[e][0]<=x<=bounds[e][1] else None
 except ValueError:return None
def lower(s):
 m=YR.match(s)
 if not m:return None
 e,y=m.groups()
 try:return max(dt.date(BASE[e]+num(y),1,1),bounds[e][0])
 except ValueError:return None
def deadlines(q):
 for m in RX.finditer(q):
  d=date(m[0]);tail=q[m.end():]
  if d is None or not re.match(r'までに[^。]{0,180}(?:しなければならない|するものとする|努めなければならない)',tail):continue
  prefix=q[:m.start()]
  if prefix.count('「')>prefix.count('」') or prefix.count('『')>prefix.count('』'):continue
  yield m[0],d
def scan(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={};prom=collections.defaultdict(set);orig=collections.defaultdict(set)
 for r in rows:
  if d:=date(r['公布日']):orig[r['法令ID']].add(d);prom[r['法令番号']].add(d)
  if d:=date(r['改正法令公布日']):prom[r['改正法令番号']].add(d)
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 counts=collections.Counter();res=[]
 for lid,(d,v,n) in sorted(chosen.items()):
  r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for sc in r.xpath('LawBody/MainProvision|LawBody/SupplProvision'):
   amend=sc.get('AmendLawNum','')
   if amend:
    dates=prom[amend]
    ref=min(dates) if len(dates)==1 else lower(amend)
    basis='amendment-promulgation' if len(dates)==1 else 'amendment-year-lower-bound'
   else:
    dates=orig[lid];ref=min(dates) if len(dates)==1 else None;basis='original-promulgation'
   for s in sc.iter('Sentence'):
    q=''.join(''.join(s.itertext()).split())
    if 'までに' not in q:continue
    for literal,limit in deadlines(q):
     if any(p.tag in ('QuoteStruct','AmendProvision') or p.get('Delete')=='true' or p.get('Hide')=='true' for p in s.iterancestors()):continue
     counts['deadlineOccurrences']+=1
     if ref is None:counts['unknownPromulgation']+=1;continue
     if limit>=ref:continue
     counts[basis]+=1
     a=next((p.get('Num') for p in s.iterancestors() if p.tag=='Article'),None)
     res.append({'law':lid,'title':r.findtext('LawBody/LawTitle'),'revision':d+'_'+v,'scope':sc.tag,'amendLawNum':amend,'article':a,'path':s.getroottree().getpath(s),'deadline':str(limit),'referenceDate':str(ref),'basis':basis,'literal':literal,'quote':q})
 return {'asOf':day,'laws':len(chosen),'counts':counts,'candidates':res}
if __name__=='__main__':
 res=scan(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(res,ensure_ascii=False,indent=2));print(res['counts'])
