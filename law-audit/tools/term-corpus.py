"""Apply general defined-term variant checker to the current official XML corpus."""
import collections,csv,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('term',Path(__file__).with_name('term-variant-check.py'));t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
for n in z.namelist():
 m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
 if not m:continue
 lid,d,v=m.groups()
 if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
def sentences(root):
 for a in root.xpath('LawBody/MainProvision//Article'):
  if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (a,*a.iterancestors())):continue
  for s in a.iter('Sentence'):
   if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (s,*s.iterancestors())):continue
   yield a.get('Num'),''.join(s.itertext())
total=0;defs=0;withdefs=0;issues=[]
for lid,(d,v,n) in sorted(chosen.items()):
 r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
 rows=list(sentences(r));total+=len(rows);result=t.review(rows);defs+=result['definitions'];withdefs+=bool(result['definitions'])
 for item in result['candidates']:item.update(law=lid,title=r.findtext('LawBody/LawTitle'),revision=d+'_'+v);issues.append(item)
res={'asOf':day,'laws':len(chosen),'sentences':total,'definitionTerms':defs,'lawsWithDefinitions':withdefs,'candidateGroups':len(issues),'candidates':issues}
(out/'term-corpus.json').write_text(json.dumps(res,ensure_ascii=False,separators=(',',':')),encoding='utf8');print({k:v for k,v in res.items() if k!='candidates'})
