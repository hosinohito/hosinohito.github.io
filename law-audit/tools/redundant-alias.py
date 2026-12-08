"""Find a defined term repeated immediately after the definition parenthesis.
Quoted replacement text/table contexts are separated; review required.
"""
import collections,csv,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
RX=re.compile(r'（以下(?:[^「」（）]{0,100})「([^「」（）]{1,80})」と(?:いう|称する)。?）\1')
def occurrences(q):
 for m in RX.finditer(q):
  prefix=q[:m.start()]
  depth=prefix.count('「')-prefix.count('」')+prefix.count('『')-prefix.count('』')
  yield {'term':m[1],'fragment':m[0],'offset':m.start(),'quoted':depth>0}
def scan(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for name in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 counts=collections.Counter();res=[]
 for lid,(d,v,n) in sorted(chosen.items()):
  r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for sc in r.xpath('LawBody/MainProvision|LawBody/SupplProvision'):
   for s in sc.iter('Sentence'):
    q=''.join(''.join(s.itertext()).split());counts['sentences']+=1
    if '以下' not in q or 'という' not in q and '称する' not in q:continue
    for x in occurrences(q):
     parents=list(s.iterancestors())
     if any(p.tag in ('AmendProvision','QuoteStruct') or p.get('Delete')=='true' or p.get('Hide')=='true' for p in parents):continue
     context='quoted' if x['quoted'] else 'table' if any(p.tag in ('Table','TableColumn') for p in parents) else 'live-text'
     counts[context]+=1
     ar=next((p.get('Num') for p in parents if p.tag=='Article'),None)
     para=next((p.get('Num') for p in parents if p.tag=='Paragraph'),None)
     res.append(dict(x,law=lid,title=r.findtext('LawBody/LawTitle'),revision=d+'_'+v,article=ar,paragraph=para,scope=sc.tag,path=s.getroottree().getpath(s),context=context,quote=q[max(0,x['offset']-70):x['offset']+len(x['fragment'])+70]))
 return {'asOf':day,'laws':len(chosen),'counts':counts,'candidates':res}
if __name__=='__main__':
 res=scan(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(res,ensure_ascii=False,indent=2));print(res['counts'])
