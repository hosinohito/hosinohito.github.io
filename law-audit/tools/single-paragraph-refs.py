"""Flag explicit first-paragraph citations to single-paragraph articles, not missing XML nodes.
Only direct leading same-law citations are admitted; context review remains necessary."""
import collections,json,re,sys,zipfile,csv,io,importlib.util
from pathlib import Path
from lxml import etree as E
def load(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=load('relative-refs');n=load('annex-refs')
RX=re.compile(r'^第(['+n.J+r']+)条((?:[のノ]['+n.J+r']+)*)第一項')
def scan(root):
 scope=root.find('LawBody/MainProvision')
 if scope is None:return
 articles=collections.defaultdict(list)
 for a in scope.iter('Article'):
  if not any(r.excluded(x) for x in (a,*a.iterancestors())):articles[a.get('Num')].append(a)
 for e,src,chain in r.walk(scope):
  q=re.sub(r'\s+','',''.join(e.itertext()));m=RX.match(q)
  if not m:continue
  k='_'.join(str(n.num(x)) for x in [m[1],*re.findall(r'[のノ](['+n.J+r']+)',m[2])])
  if len(articles[k])!=1:continue
  a=articles[k][0];ps=[p for p in a if p.tag=='Paragraph' and not r.excluded(p)]
  if len(ps)==1 and ps[0].get('Num')=='1':
   yield {'path':src,'reference':m[0],'target':k,'quote':q,'targetText':''.join(a.itertext()).strip()[:300]}
def from_json(n):
 if isinstance(n,str):return n
 e=E.Element(n['tag'],{k:str(v) for k,v in n.get('attr',{}).items()})
 for c in n.get('children',[]):
  x=from_json(c)
  if isinstance(x,str):
   if len(e):e[-1].tail=(e[-1].tail or '')+x
   else:e.text=(e.text or '')+x
  else:e.append(x)
 return e
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for file in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',file)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,file)
 results=[]
 for lid,(d,v,file) in sorted(chosen.items()):
  root=E.fromstring(z.read(file),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for row in scan(root):results.append(dict(row,law=lid,revision=d+'_'+v))
 out.write_text(json.dumps({'asOf':day,'laws':len(chosen),'candidates':results},ensure_ascii=False,indent=2))
 print(len(results))
if __name__=='__main__':main()
