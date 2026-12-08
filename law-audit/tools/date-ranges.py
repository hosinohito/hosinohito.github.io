"""Screen narrow explicit calendar intervals, including omitted same-year/month forms."""
import collections,csv,datetime as dt,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
sp=importlib.util.spec_from_file_location('dates',Path(__file__).with_name('prelaw-deadlines.py'));d=importlib.util.module_from_spec(sp);sp.loader.exec_module(d)
N='['+d.C+']+'
PAIR=re.compile(r'(?P<first>(?:明治|大正|昭和|平成|令和)'+N+'年'+N+'月'+N+r'日)から(?P<second>(?:(?:明治|大正|昭和|平成|令和)'+N+'年'+N+'月'+N+'日|同年'+N+'月'+N+'日|同月'+N+'日|'+N+'月'+N+'日|'+N+r'日))まで')
def intervals(q):
 for m in PAIR.finditer(q):
  p=q[:m.start()]
  if p.count('「')>p.count('」') or p.count('『')>p.count('』'):continue
  a=d.date(m['first']);s=m['second'];b=d.date(s)
  if a and b is None and not re.match('明治|大正|昭和|平成|令和',s):
   try:
    z=re.fullmatch(r'(?:同年)?('+N+'月)?(?:同月)?('+N+'日)',s)
    if z:b=dt.date(a.year,d.num(z[1][:-1]) if z[1] else a.month,d.num(z[2][:-1]))
   except ValueError:pass
  if a is None or b is None:continue
  yield {'fragment':m[0],'start':str(a),'end':str(b),'reverse':a>b,'sameDay':a==b,'abbreviated':not bool(d.RX.fullmatch(s))}
def scan(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if m:
   lid,dv,v=m.groups()
   if dv<=day and (lid,dv+'_'+v) not in future and (lid not in chosen or (dv,v)>chosen[lid][:2]):chosen[lid]=(dv,v,n)
 c=collections.Counter();res=[];formats=set()
 for lid,(dv,v,n) in sorted(chosen.items()):
  r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for sc in r.xpath('LawBody/MainProvision|LawBody/SupplProvision'):
   for s in sc.iter('Sentence'):
    q=''.join(''.join(s.itertext()).split())
    if '日から' not in q or 'まで' not in q:continue
    for g in intervals(q):
     if any(p.tag in ('QuoteStruct','AmendProvision') or p.get('Delete')=='true' or p.get('Hide')=='true' for p in s.iterancestors()):continue
     c['intervals']+=1;c['reverse']+=g['reverse'];c['sameDay']+=g['sameDay'];c['abbreviated']+=g['abbreviated']
     formats.add((g['start'],g['end'],g['reverse']))
     if g['reverse']:res.append(dict(g,law=lid,title=r.findtext('LawBody/LawTitle'),revision=dv+'_'+v,path=s.getroottree().getpath(s),scope=sc.tag,quote=q))
 return {'asOf':day,'laws':len(chosen),'counts':c,'forms':len(formats),'candidates':res},formats
if __name__=='__main__':
 res,forms=scan(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(res,ensure_ascii=False,indent=2));Path(sys.argv[3]+'.forms.json').write_text(json.dumps(sorted(forms)));print(res['counts'],res['forms'])
