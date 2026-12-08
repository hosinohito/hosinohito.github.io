"""Resolve narrow same-sentence anaphoric references with a verified leading antecedent.
No cross-sentence/quoted/read-replacement references are inferred.
"""
import collections,csv,gzip,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def load(name,file):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
rel=load('relative','relative-refs.py');number=load('number','annex-refs.py')
J=number.J
named=re.compile(r'^第(['+J+r']+)(条|項|号)((?:の['+J+r']+)*)')
same=re.compile(r'同([条項号])')
interference=re.compile(r'第['+J+r']+[条項号]|[前次](?:['+J+r']+)?[条項号]|同[法令条項号]|本[条項号]|この[法律条項号]|別表|読み替|読替|準用|[「」『』（）()]')
def target(e,path,chain,scope,q):
 r=rel.relative(e,chain,scope)
 if r:
  _,m,dst,s=r
  return m.end(),m[2],dst,s
 m=named.match(q)
 if not m:return None
 kind=rel.KIND[m[2]];source=next((v for v in reversed(chain) if v.tag==kind),None)
 if source is None:return None
 if kind=='Item' and any(x.tag.startswith('Subitem') for x in chain):return None
 k='_'.join(str(number.num(v)) for v in [m[1],*re.findall(r'の(['+J+r']+)',m[3])])
 if kind=='Article':
  candidates=[v for v in scope.iter('Article') if not any(rel.excluded(a) for a in (v,*v.iterancestors()))]
 else:candidates=[v for v in source.getparent() if v.tag==kind and not rel.excluded(v)]
 hits=[v for v in candidates if v.get('Num')==k]
 if len(hits)!=1:return m.end(),m[2],None,'antecedent-unresolved'
 target=tuple((a.tag,a.get('Num')) for a in [*reversed(list(hits[0].iterancestors())),hits[0]] if a.tag in rel.TAGS)
 return m.end(),m[2],target,'resolved'
def scan(root):
 body=root.find('LawBody')
 for i,scope in enumerate(body):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  for e,path,chain in rel.walk(scope):
   q=re.sub(r'\s+','', ''.join(e.itertext()))
   matches=list(same.finditer(q))
   if not matches:continue
   t=target(e,path,chain,scope,q)
   # only first same reference after a leading antecedent, with no competing reference
   for m in matches:
    reason='unresolved';dst=None
    if not t:reason='no-leading-antecedent'
    elif t[3]!='resolved':reason='antecedent-unresolved'
    elif t[1]!=m[1]:reason='different-level'
    elif interference.search(q[t[0]:m.start()]):reason='intervening-context'
    elif m.start()<t[0] or m.start()-t[0]>100:reason='distant-antecedent'
    else:reason='resolved';dst=t[2]
    yield {'scope':scope.tag,'scopeIndex':i,'amendLawNum':scope.get('AmendLawNum'),'path':path,'sentence':e.get('Num'),'reference':m[0],'antecedent':q[:t[0]] if t else None,'target':dst,'status':reason,'position':m.start(),'quote':q if reason=='resolved' else None}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 counts=collections.Counter();samples=collections.defaultdict(list)
 with gzip.open(out/'context-refs.jsonl.gz','wt') as f:
  for lid,(d,v,n) in sorted(chosen.items()):
   root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for row in scan(root):
    row.update(law=lid,revision=d+'_'+v,title=root.findtext('LawBody/LawTitle'));key=row['reference']+'_'+row['status'];counts[key]+=1
    if len(samples[key])<5:samples[key].append(row)
    if row['status']=='resolved':f.write(json.dumps(row,ensure_ascii=False)+'\n')
 result={'asOf':day,'laws':len(chosen),'counts':counts,'examples':samples}
 (out/'context-refs-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts)
if __name__=='__main__':main()
