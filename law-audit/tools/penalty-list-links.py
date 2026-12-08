"""Link enumerated violation clauses below explicitly classified penalty sentences."""
import collections,csv,gzip,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
sp=importlib.util.spec_from_file_location('p',Path(__file__).with_name('penalty-links.py'));p=importlib.util.module_from_spec(sp);sp.loader.exec_module(p)
sp=importlib.util.spec_from_file_location('r',Path(__file__).with_name('relative-refs.py'));r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(x['法令ID'],x['本文URL'].rsplit('/',1)[-1]) for x in rows if x.get('未施行')};chosen={}
 for name in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 owners=collections.defaultdict(set)
 for line in gzip.open(out/'norms.jsonl.gz','rt'):
  x=json.loads(line)
  if x['normType']=='penalty':owners[x['law']].add((x['scopeIndex'],tuple(map(tuple,x['path']))))
 inv=collections.defaultdict(set)
 for line in gzip.open(out/'provisions.jsonl.gz','rt'):
  lid,rev,scope,path=json.loads(line)
  if lid in owners:inv[(lid,rev,scope)].add(tuple(map(tuple,path)))
 c=collections.Counter();examples=collections.defaultdict(list)
 with gzip.open(out/'penalty-list-links.jsonl.gz','wt') as f:
  for lid,parents in owners.items():
   d,v,name=chosen[lid];rev=d+'_'+v;root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for si,scope in enumerate(root.find('LawBody')):
    if scope.tag not in ('MainProvision','SupplProvision'):continue
    scopekey=scope.tag+':'+str(si)
    for e,path,chain in r.walk(scope):
     if len(path)<2 or (si,path[:-1]) not in parents:continue
     c['child-sentences']+=1;q=re.sub(r'\s+','', ''.join(e.itertext()));m=p.parse(q)
     if not m:c['other-form']+=1;continue
     target,expr=m;status='target-exists' if target in inv[(lid,rev,scopekey)] else 'local-target-unresolved';c[status]+=1
     rec={'law':lid,'revision':rev,'scope':scopekey,'source':path,'target':target,'reference':expr,'status':status};f.write(json.dumps(rec,ensure_ascii=False)+'\n')
     if len(examples[status])<10:examples[status].append(rec)
 result={'asOf':day,'counts':c,'examples':examples}
 (out/'penalty-list-links-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(c)
if __name__=='__main__':main()
