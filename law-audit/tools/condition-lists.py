"""Extract explicitly quantified condition lists with XML child-item structure.
Only clear 'all/any' quantifiers are mapped to boolean condition sets.
"""
import collections,csv,gzip,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
sp=importlib.util.spec_from_file_location('r',Path(__file__).with_name('relative-refs.py'));r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
sp=importlib.util.spec_from_file_location('n',Path(__file__).with_name('norm-v2.py'));n=importlib.util.module_from_spec(sp);sp.loader.exec_module(n)
quant=re.compile(r'次(?:の(?:各号|各項|いずれかの号|いずれか|全て|すべて|いずれをも)|に掲げる(?:各号|要件|条件|事項|場合)?)(?:に掲げる(?:要件|条件|事項|場合)?|の)?(?:の)?(いずれか|いずれにも|いずれも|全て|すべて|全てに|すべてに)')
def classify(s):
 # Explicit phrases, not mere "次に掲げる": labels and effects may differ.
 if '次の各号のいずれか' in s or '次のいずれか' in s:return 'any'
 if '次の各号のいずれにも' in s or '次の各号のいずれも' in s or '次の全て' in s or '次のすべて' in s:return 'all'
 m=quant.search(s)
 if m:return 'any' if m[1]=='いずれか' else 'all'
 return None
def own(e):
 return re.sub(r'\s+','', ''.join(e.itertext()))
def scan(root):
 body=root.find('LawBody')
 for i,scope in enumerate(body):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  for e,path,chain in r.walk(scope):
   parent=e.getparent().getparent();q=own(e)
   if '「' in q or '『' in q:continue # source wording in quotations has separate applicability
   mode=classify(q)
   if not mode:continue
   tag='Item' if parent.tag=='Paragraph' else 'Subitem1' if parent.tag=='Item' else 'Subitem'+str(int(parent.tag[7:])+1) if parent.tag.startswith('Subitem') else None
   items=[x for x in parent if x.tag==tag and not r.excluded(x)]
   keys=[x.get('Num') for x in items];valid=bool(items) and None not in keys and len(keys)==len(set(keys))
   modal=n.parse(q)
   neg=bool(re.search(r'(?:いずれにも|いずれも|全て|すべて)(?:に)?(?:該当しない|適合しない|満たさない)',q))
   status='quantified-list' if valid and not neg else 'negation-unresolved' if neg else 'list-structure-unresolved'
   yield {'scope':scope.tag,'scopeIndex':i,'path':path,'sentence':e.get('Num'),'mode':mode,'negation':neg,'itemCount':len(items),'itemKeys':keys,'status':status,'modalType':modal['type'] if modal else None}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(x['法令ID'],x['本文URL'].rsplit('/',1)[-1]) for x in rows if x.get('未施行')};chosen={}
 for name in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 counts=collections.Counter();samples=collections.defaultdict(list);sizes=collections.Counter()
 with gzip.open(out/'condition-lists.jsonl.gz','wt') as f:
  for lid,(d,v,name) in sorted(chosen.items()):
   root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for x in scan(root):
    x.update(law=lid,revision=d+'_'+v);key=x['mode']+'_'+x['status'];counts[key]+=1
    if x['status']=='quantified-list':sizes[(x['mode'],x['itemCount'])]+=1
    if len(samples[key])<8:samples[key].append(x)
    f.write(json.dumps(x,ensure_ascii=False)+'\n')
 result={'asOf':day,'laws':len(chosen),'counts':counts,'sizes':[[a,b,c] for (a,b),c in sorted(sizes.items())],'examples':samples}
 (out/'condition-lists-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts)
if __name__=='__main__':main()
