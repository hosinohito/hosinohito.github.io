"""Check ordered endpoints of sentence-leading same-scope provision ranges.
Limited to explicit matching granularity: article, paragraph or item.
"""
import collections,csv,gzip,io,json,re,sys,zipfile,importlib.util
from pathlib import Path
from lxml import etree as E
spec=importlib.util.spec_from_file_location('a',Path(__file__).with_name('annex-refs.py'))
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
J=a.J
N=r'(['+J+r']+)((?:[のノ]['+J+r']+)*)'
rx=re.compile(r'^(?:この(?:法律|政令|省令|府令|規則|命令)の?)?第'+N+r'(条|項|号)から第'+N+r'(条|項|号)まで')
# Japanese branch numerals normally follow 条: 第一条の二
rxarticle=re.compile(r'^(?:この(?:法律|政令|省令|府令|規則|命令)の?)?第(['+J+r']+)条((?:[のノ]['+J+r']+)*)から第(['+J+r']+)条((?:[のノ]['+J+r']+)*)まで')
KIND={'条':'Article','項':'Paragraph','号':'Item'}
TAGS=a.TAGS
def nkey(n,b):
 return '_'.join(str(a.num(s)) for s in [n,*re.findall(r'[のノ](['+J+r']+)',b)])
def excluded(e):
 return e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true'
def path(e):return tuple((x.tag,x.get('Num')) for x in (*reversed(list(e.iterancestors())),e) if x.tag in TAGS)
def classify(q):
 m=rxarticle.match(q)
 if m:return m[0],'Article',nkey(m[1],m[2]),nkey(m[3],m[4])
 m=rx.match(q)
 if m and m[3]==m[6] and not m[2] and not m[5]:return m[0],KIND[m[3]],nkey(m[1],''),nkey(m[4],'')
def scan(root):
 body=root.find('LawBody')
 for si,scope in enumerate(body):
  if scope.tag!='MainProvision':continue
  arts=[x for x in scope.iter('Article') if not any(excluded(y) for y in (x,*x.iterancestors()))]
  for p,s in a.walk(scope):
   q=a.text(s);m=classify(q)
   if not m:continue
   quote,kind,lo,hi=m
   if kind=='Article':group=arts
   else:
    parentkind='Article' if kind=='Paragraph' else 'Paragraph'
    par=next((x for x in s.iterancestors() if x.tag==parentkind),None)
    if par is None:continue
    if kind=='Item' and any(t.startswith('Subitem') for t,v in p):continue
    group=[x for x in par if x.tag==kind and not excluded(x)]
   labels=[x.get('Num') for x in group];n1,n2=labels.count(lo),labels.count(hi)
   status='ambiguous' if n1>1 or n2>1 else 'endpoint-missing' if not n1 or not n2 else 'reversed' if labels.index(lo)>labels.index(hi) else 'ordered'
   yield dict(scopeIndex=si,path=p,quote=q,reference=quote,kind=kind,lo=lo,hi=hi,status=status,positions=[labels.index(lo),labels.index(hi)] if n1==n2==1 else None,group=labels if status!='ordered' else None)
def run():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
 future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 counts=collections.Counter();samples=collections.defaultdict(list)
 with gzip.open(out/'range-refs.jsonl.gz','wt',encoding='utf8') as f:
  for lid,(d,v,n) in sorted(chosen.items()):
   r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for row in scan(r):
    row.update(law=lid,revision=d+'_'+v,title=r.findtext('LawBody/LawTitle'))
    k=row['kind']+'_'+row['status'];counts[k]+=1
    if len(samples[k])<5:samples[k].append(row)
    f.write(json.dumps(row,ensure_ascii=False)+'\n')
 result={'asOf':day,'laws':len(chosen),'counts':counts,'samples':samples}
 (out/'range-refs-summary.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 print(json.dumps(counts,ensure_ascii=False))
if __name__=='__main__':run()
