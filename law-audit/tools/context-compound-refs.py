"""Conservative compound leading antecedent + same-level references.
Only same-sentence explicit numbers, same XML scope, no competing context.
"""
import collections,csv,gzip,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def load(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
c=load('context-refs');rel=c.rel
J=c.J
U=re.compile(r'第(['+J+r']+)([条項号])((?:の['+J+r']+)*)')
SAME=re.compile(r'同([条項号])')
LEVEL={'条':0,'項':1,'号':2}
def parse_tail(text,pos,base):
 current=list(base);start=pos
 while (m:=U.match(text,pos)):
  d=LEVEL[m[2]]
  if d!=len(current):break
  n='_'.join(str(c.number.num(x)) for x in [m[1],*re.findall(r'の(['+J+r']+)',m[3])])
  current.append((rel.KIND[m[2]],n));pos=m.end()
 return tuple(current),pos
def get_antecedent(q,source):
 m=U.match(q)
 if not m:return None
 d=LEVEL[m[2]]
 if len(source)<d or any(t.startswith('Subitem') for t,n in source) and d>=2:return None
 n='_'.join(str(c.number.num(x)) for x in [m[1],*re.findall(r'の(['+J+r']+)',m[3])])
 return parse_tail(q,m.end(),source[:d]+((rel.KIND[m[2]],n),))
def scan(root):
 body=root.find('LawBody')
 if body is None:return
 for si,scope in enumerate(body):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  nodes=collections.Counter()
  for a in scope.iter():
   if a.tag not in rel.TAGS or any(rel.excluded(x) for x in (a,*a.iterancestors())):continue
   p=tuple((v.tag,v.get('Num')) for v in [*reversed(list(a.iterancestors())),a] if v.tag in rel.TAGS)
   nodes[p]+=1
  for e,source,chain in rel.walk(scope):
   q=re.sub(r'\s+','', ''.join(e.itertext()))
   if '同' not in q:continue
   ant=get_antecedent(q,source)
   if not ant:continue
   p,end=ant
   if len(p)<2 or not nodes[p]==1 or nodes[source]!=1:continue
   if q[end:].startswith(('から','及び','又は','若しくは','まで','のうち')):continue
   for m in SAME.finditer(q,end):
    d=LEVEL[m[1]]
    if d>=len(p) or m.start()-end>100 or c.interference.search(q[end:m.start()]):continue
    # A repeated reference with an explicit child path is kept complete.
    dst,stop=parse_tail(q,m.end(),p[:d+1])
    if q[stop:].startswith(('から','及び','又は','若しくは','まで','のうち')):continue
    if len(dst)<2 or nodes[dst]!=1:continue
    # Count only additions beyond the older simple leading-antecedent resolver.
    if len(p)==len(source[:LEVEL[U.match(q)[2]]])+1 and len(dst)==d+1:continue
    yield {'scopeIndex':si,'scope':scope.tag,'path':source,'sentence':e.get('Num'),'antecedent':q[:end],'reference':q[m.start():stop],'position':m.start(),'target':dst,'quote':q,'status':'resolved'}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 count=collections.Counter();examples=[];ids=set()
 with gzip.open(out/'context-compound-refs.jsonl.gz','wt') as f:
  for lid,(d,v,n) in sorted(chosen.items()):
   root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for row in scan(root):
    row.update(law=lid,revision=d+'_'+v);count[row['reference'][:2]]+=1;ids.add((lid,row['scopeIndex'],tuple(row['target'])))
    if len(examples)<20:examples.append(row)
    f.write(json.dumps(row,ensure_ascii=False)+'\n')
 result={'asOf':day,'laws':len(chosen),'counts':count,'uniqueTargets':len(ids),'examples':examples}
 (out/'context-compound-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result['counts'],len(ids))
if __name__=='__main__':main()
