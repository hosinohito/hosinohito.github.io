"""Same sentence, differing single quantity: narrow candidate screen, not a contradiction proof."""
import collections,importlib.util,io,csv,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
sp=importlib.util.spec_from_file_location('numeric',Path(__file__).with_name('numeric-intervals.py')); n=importlib.util.module_from_spec(sp);sp.loader.exec_module(n)
N=n.N;U=n.u
rx=re.compile(r'('+N+r')('+U+r')(?![間中目])')
def signature(q):
    if len(q)<20 or len(q)>400 or any(t in q for t in ('「','『','それぞれ','次の','前項','同項','前条','同条','当該','各号')):return
    if not any(t in q for t in ('とする','としなければ','でなければ','を超えてはならない','以上であること','以下であること','を納付')):return
    hits=list(rx.finditer(q))
    if len(hits)!=1:return
    m=hits[0]
    tail=q[m.end():]
    if (m[2]=='分' and tail.startswith('の')) or (m[2]=='年' and tail.startswith('度')):return
    try:val=n.rational(m[1])*n.units[m[2]][1]
    except (ValueError,TypeError):return
    return q[:m.start()]+'<'+n.units[m[2]][0]+'>'+q[m.end():],str(val)
def scan(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(x['法令ID'],x['本文URL'].rsplit('/',1)[-1]) for x in rows if x.get('未施行')};chosen={}
 for name in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 groups=[];counts=collections.Counter()
 for lid,(d,v,name) in sorted(chosen.items()):
  root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  sc=root.find('LawBody/MainProvision')
  if sc is None:continue
  g=collections.defaultdict(list)
  for e,path,chain in n.r.walk(sc):
   q=re.sub(r'\s+','', ''.join(e.itertext()))
   counts['sentences']+=1
   s=signature(q)
   if s:
    counts['eligible']+=1
    g[s[0]].append({'path':path,'text':q,'quantity':s[1]})
  for key,rs in g.items():
   if len({r['quantity'] for r in rs})>1:
    groups.append({'law':lid,'revision':d+'_'+v,'signature':key,'rows':rs})
 return {'asOf':day,'laws':len(chosen),'counts':counts,'groups':groups}
if __name__=='__main__':
 x=scan(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(x,ensure_ascii=False,indent=2));print(x['laws'],x['counts'],len(x['groups']))
