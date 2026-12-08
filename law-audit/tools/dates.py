"""Check literal calendar dates and explicitly worded deadlines in e-Gov XML."""
import csv,collections,io,json,re,sys,zipfile,datetime
from pathlib import Path
from lxml import etree as E
z=zipfile.ZipFile(sys.argv[1]);today=sys.argv[2];out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
for n in z.namelist():
 m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
 if not m:continue
 lid,d,v=m.groups()
 if d<=today and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
D={c:i for i,c in enumerate('〇一二三四五六七八九')};D['零']=0;C='元〇零一二三四五六七八九十百０-９0-9'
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
eras={'大正':1911,'昭和':1925,'平成':1988,'令和':2018}
bounds={'大正':(datetime.date(1912,7,30),datetime.date(1926,12,24)),'昭和':(datetime.date(1926,12,25),datetime.date(1989,1,7)),'平成':(datetime.date(1989,1,8),datetime.date(2019,4,30)),'令和':(datetime.date(2019,5,1),datetime.date.max)}
rx=re.compile(r'(大正|昭和|平成|令和)(['+C+r']+)年(['+C+r']+)月(['+C+r']+)日')
def walk(e,path=()):
 if e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true':return
 if e.tag in ('Article','Paragraph','Item') or re.fullmatch(r'Subitem\d+',e.tag):path+=((e.tag,e.get('Num','')),)
 yield e,path
 for c in e:yield from walk(c,path)
def t(e):return ''.join(e.itertext()) if e is not None else ''
counts=collections.Counter();bad=[];past=[]
for lid,(d,v,n) in sorted(chosen.items()):
 root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody');title=t(body.find('LawTitle'))
 for si,sc in enumerate(body):
  if sc.tag not in ('MainProvision','SupplProvision'):continue
  for e,path in walk(sc):
   if e.tag!='Sentence':continue
   s=t(e)
   for m in rx.finditer(s):
    counts['literal_dates']+=1;era,y,mo,day=m.groups()
    try:date=datetime.date(eras[era]+num(y),num(mo),num(day))
    except ValueError:
     bad.append([lid,title,d+'_'+v,sc.tag,si,path,m[0],'invalid-calendar',s]);continue
    lo,hi=bounds[era]
    if not lo<=date<=hi:bad.append([lid,title,d+'_'+v,sc.tag,si,path,m[0],'outside-era',s]);continue
    if sc.tag=='MainProvision' and date.strftime('%Y%m%d')<today and re.match(r'までに[^。]{0,180}(?:しなければならない|するものとする|努めなければならない)',s[m.end():]):
     past.append([lid,title,d+'_'+v,sc.tag,si,path,m[0],'past-deadline',s])
counts['calendar_candidates']=len(bad);counts['past_deadline_candidates']=len(past)
(out/'date-check.json').write_text(json.dumps({'date':today,'counts':counts,'calendar':bad,'past':past},ensure_ascii=False,separators=(',',':')),encoding='utf8');print(dict(counts))

summary={'date':today,'counts':dict(counts),'past':past,'calendarExamples':bad[:5],'calendarInvalid':sum(r[7]=='invalid-calendar' for r in bad)}
(out/'date-summary.json').write_text(json.dumps(summary,ensure_ascii=False,separators=(',',':')),encoding='utf8')
