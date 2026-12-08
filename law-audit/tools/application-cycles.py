"""Detect narrow same-law application-reference loops.
Only leading explicit article/paragraph references in a single sentence ending
in '準用する' or '適用する'; distinguish graph cycles from legal contradictions.
"""
import collections,csv,gzip,io,json,re,sys,zipfile,importlib.util
from pathlib import Path
from lxml import etree as E
def load(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=load('relative-refs');n=load('annex-refs')
J=n.J
REF=re.compile(r'^第(['+J+r']+)条((?:[のノ]['+J+r']+)*)(?:第(['+J+r']+)項)?の規定[はを]')
END=re.compile(r'(準用する|適用する)。?$')
MIX=re.compile(r'[「」『』]|改正前|読み替|読替|旧法|この限りでない|第['+J+r']+[条項号]|同[条項号]|[前次][条項号]|この[条項号]')
def cycles(edges):
 graph=collections.defaultdict(set);nodes=set()
 for a,b in edges:graph[a].add(b);nodes.update((a,b))
 # Iterative Kosaraju avoids recursion limits on unexpected large graphs.
 visited=set();order=[]
 for root in nodes:
  if root in visited:continue
  stack=[(root,False)]
  while stack:
   v,done=stack.pop()
   if done:order.append(v);continue
   if v in visited:continue
   visited.add(v);stack.append((v,True));stack.extend((w,False) for w in graph[v] if w not in visited)
 rev=collections.defaultdict(set)
 for a,b in edges:rev[b].add(a)
 seen=set();result=[]
 for v in reversed(order):
  if v in seen:continue
  stack=[v];seen.add(v);group=[]
  while stack:
   a=stack.pop();group.append(a)
   for b in rev[a]:
    if b not in seen:seen.add(b);stack.append(b)
  if len(group)>1 or group[0] in graph[group[0]]:result.append(sorted(group))
 return result
def scan(root):
 body=root.find('LawBody')
 if body is None:return
 for si,scope in enumerate(body):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  inv=collections.Counter();edges=collections.defaultdict(list)
  for a in scope.iter():
   if a.tag not in ('Article','Paragraph') or any(r.excluded(x) for x in (a,*a.iterancestors())):continue
   p=tuple((x.tag,x.get('Num')) for x in [*reversed(list(a.iterancestors())),a] if x.tag in r.TAGS)
   inv[p]+=1
  for e,src,chain in r.walk(scope):
   if len(src)!=2 or src[0][0]!='Article' or src[1][0]!='Paragraph':continue
   q=re.sub(r'\s+','', ''.join(e.itertext()));m=REF.match(q);end=END.search(q)
   if not (m and end) or MIX.search(q[m.end():end.start()]):continue
   art='_'.join(str(n.num(v)) for v in [m[1],*re.findall(r'[のノ](['+J+r']+)',m[2])])
   dst=(('Article',art),)
   if m[3]:dst+=(('Paragraph',str(n.num(m[3]))),)
   elif inv[dst]==1:
    pars=[p for p in inv if len(p)==2 and p[:1]==dst and inv[p]==1]
    if len(pars)!=1:continue
    dst=pars[0]
   if inv[src]!=1 or inv[dst]!=1:continue
   edges[(src,dst)].append(q)
  groups=cycles(edges)
  yield {'scope':scope.tag,'scopeIndex':si,'edges':len(edges),'edgesRaw':list(edges),'cycles':[{'nodes':g,'quotes':[{'source':a,'target':b,'text':z} for (a,b),rows in edges.items() if a in g and b in g for z in rows]} for g in groups]}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for file in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',file)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,file)
 edges=0;found=[]
 with gzip.open(out/'application-edges.jsonl.gz','wt') as f:
  for lid,(d,v,file) in sorted(chosen.items()):
   root=E.fromstring(z.read(file),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for row in scan(root):
    edges+=row['edges']
    for a,b in row['edgesRaw']:f.write(json.dumps([lid,d+'_'+v,row['scopeIndex'],a,b],ensure_ascii=False)+'\n')
    for hit in row['cycles']:found.append(dict(hit,law=lid,revision=d+'_'+v,scope=row['scope'],scopeIndex=row['scopeIndex'],title=root.findtext('LawBody/LawTitle')))
 result={'asOf':day,'laws':len(chosen),'edges':edges,'cycleCount':len(found),'cycles':found}
 (out/'application-cycles.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(edges,len(found))
if __name__=='__main__':main()
