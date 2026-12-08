"""Compare third-party delegation hypotheses with selected e-Gov XML.
The source dataset is 条文くん（司法書士法人そうぞう）, CC BY 4.0.
Existence and instrument class checks do not establish legal authority.
"""
import collections,csv,gzip,hashlib,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def norm(s):return re.sub(r'\s+','',s or '')
def excluded(e):return e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true'
def load(z,n):
 r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
 a={}
 for art in r.xpath('LawBody/MainProvision//Article'):
  if any(excluded(e) for e in (art,*art.iterancestors())):continue
  k=art.get('Num')
  if k in a:a[k]=None;continue
  p={}
  for para in art.findall('Paragraph'):
   if excluded(para):continue
   j=para.get('Num')
   if j in p:p[j]=None;continue
   items={}
   for i in para.findall('Item'):
    if excluded(i):continue
    key=i.get('Num')
    items[key]=None if key in items else norm(''.join(i.itertext()))
   p[j]=(norm(''.join(para.itertext())),items)
  a[k]=p
 return r.get('LawType'),a
def locate(a,art,p,i):
 x=a.get(art)
 if x is None:return None
 if not p:return '' # article only
 y=x.get(p)
 if y is None:return None
 return y[1].get(i) if i else y[0]
def type_check(kind,t):
 expected={'政令':{'CabinetOrder'},'省令':{'MinisterialOrdinance'},'財務省令':{'MinisterialOrdinance'},'主務省令':{'MinisterialOrdinance'},'内閣府令':{'MinisterialOrdinance'},'委員会規則':{'Rule'},'規則':{'Rule'},'命令':{'CabinetOrder','MinisterialOrdinance','Rule','ImperialOrder'}}
 return None if kind not in expected else t in expected[kind]
def main(zip_path,source,day,output):
 z=zipfile.ZipFile(zip_path);out=Path(output)
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 # Source grouped by law, targets cached using compact inventory only.
 from functools import lru_cache
 @lru_cache(maxsize=64)
 def get(lid):return load(z,chosen[lid][2]) if lid in chosen else (None,{})
 counts=collections.Counter();kinds=collections.Counter();bytype=collections.Counter();samples=collections.defaultdict(list)
 with gzip.open(source,'rt') as f,gzip.open(out/'delegation-verified.jsonl.gz','wt') as w:
  for line in f:
   r=json.loads(line);lid=r['law_id'];kind=r['kind'];counts['rows']+=1;kinds[kind]+=1
   art=r['from_article_id'].removeprefix(lid+'_Art')
   t,a=get(lid);body=locate(a,art,r.get('paragraph'),r.get('item'))
   expr=norm(r['expr'])
   if body is None:counts['source-location-unresolved']+=1;continue
   if not expr or expr not in body:counts['source-expression-unmatched']+=1;continue
   counts['source-expression-matched']+=1
   if not r['candidates']:counts['no-target-hypothesis']+=1;continue
   for c in r['candidates']:
    dest=c['law_id'];dt,da=get(dest);counts['candidate-edges']+=1
    if dt is None:status='law-unavailable'
    elif locate(da,c.get('article'),c.get('paragraph'),c.get('item')) is None:status='target-location-unresolved'
    else:
     match=type_check(kind,dt);status='instrument-class-compatible' if match is True else 'instrument-class-different' if match is False else 'instrument-class-unspecified'
    counts[status]+=1;bytype[kind+' / '+str(dt)]+=1
    rec=[lid,art,r.get('paragraph'),kind,dest,c.get('article'),c.get('paragraph'),c.get('item'),dt,status]
    w.write(json.dumps(rec,ensure_ascii=False)+'\n')
    if len(samples[status])<12:samples[status].append(rec)
 result={'asOf':day,'sourceAsOf':'2026-11-29','counts':counts,'kinds':kinds,'instrumentClasses':bytype,'samples':samples,'sha256':hashlib.sha256(Path(source).read_bytes()).hexdigest(),'attribution':'出典: e-Gov法令検索（デジタル庁）。条文くん（司法書士法人そうぞう）が加工、2026-12-07版 CC BY 4.0。当サイトで独自照合。'}
 (out/'delegation-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts)
if __name__=='__main__':main(*sys.argv[1:])
