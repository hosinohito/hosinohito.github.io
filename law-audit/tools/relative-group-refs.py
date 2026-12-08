"""Resolve leading relative plural spans (前二項, 次三条, 前各号).
Scope and sequential XML positions are explicit; no textual meaning inferred.
"""
import collections,csv,gzip,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def load(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
r=load('relative-refs');n=load('annex-refs')
J=n.J
RX=re.compile(r'^(前|次)(各|['+J+r']+)(条|項|号)')
def path(e):
 return tuple((x.tag,x.get('Num')) for x in [*reversed(list(e.iterancestors())),e] if x.tag in r.TAGS)
def scan(root):
 body=root.find('LawBody')
 if body is None:return
 for si,scope in enumerate(body):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  articles=[a for a in scope.iter('Article') if not any(r.excluded(x) for x in (a,*a.iterancestors()))]
  for e,src,chain in r.walk(scope):
   q=re.sub(r'\s+','', ''.join(e.itertext()));m=RX.match(q)
   if not m:continue
   kind=r.KIND[m[3]]
   if m[2]=='各' and (m[1]=='次' or kind=='Article'):continue # not an explicit bounded span; chapter boundaries may matter
   if kind=='Item' and any(a.tag.startswith('Subitem') for a in chain):continue
   parent=next((a for a in reversed(chain) if a.tag==kind),None)
   if parent is None:continue
   seq=articles if kind=='Article' else [a for a in parent.getparent() if a.tag==kind and not r.excluded(a)]
   if parent not in seq:continue
   i=seq.index(parent);count=i if m[2]=='各' else n.num(m[2])
   if not count or count>1000:continue
   lo,hi=(i-count,i) if m[1]=='前' else (i+1,i+1+count)
   if lo<0 or hi>len(seq):
    yield {'scope':scope.tag,'scopeIndex':si,'path':src,'reference':m[0],'status':'boundary','quote':q,'targets':[]};continue
   targets=[path(x) for x in seq[lo:hi]]
   nums=collections.Counter(x.get('Num') for x in seq)
   if any(nums[t[-1][1]]!=1 or any(x[1] is None for x in t) for t in targets):continue
   yield {'scope':scope.tag,'scopeIndex':si,'path':src,'reference':m[0],'status':'resolved','quote':q,'targets':targets}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for file in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',file)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,file)
 counts=collections.Counter();examples=collections.defaultdict(list);edges=0
 with gzip.open(out/'relative-group-refs.jsonl.gz','wt') as f,gzip.open(out/'relative-group-occurrences.jsonl.gz','wt') as occ:
  for lid,(d,v,file) in sorted(chosen.items()):
   root=E.fromstring(z.read(file),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for row in scan(root):
    row.update(law=lid,revision=d+'_'+v);key=row['status'];counts[key]+=1
    if len(examples[key])<15:examples[key].append(row)
    occ.write(json.dumps(row,ensure_ascii=False)+'\n')
    for target in row['targets']:
     edges+=1;f.write(json.dumps(dict(row,target=target),ensure_ascii=False)+'\n')
 result={'asOf':day,'laws':len(chosen),'counts':counts,'edges':edges,'examples':examples}
 (out/'relative-group-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts,edges)
if __name__=='__main__':main()

