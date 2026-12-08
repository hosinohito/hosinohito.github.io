"""Find duplicated condition text under explicit all/any lists.
Identical text is only a redundancy candidate; nested and deictic clauses are excluded.
"""
import collections,gzip,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
sp=importlib.util.spec_from_file_location('r',Path(__file__).with_name('relative-refs.py'));r=importlib.util.module_from_spec(sp);sp.loader.exec_module(r)
sp=importlib.util.spec_from_file_location('q',Path(__file__).with_name('condition-lists.py'));q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q)
p=Path(sys.argv[1]);z=zipfile.ZipFile(sys.argv[2]);wanted=collections.defaultdict(dict)
for line in gzip.open(p/'condition-lists.jsonl.gz','rt'):
 x=json.loads(line)
 if x['status']=='quantified-list':wanted[x['law']][(x['scopeIndex'],tuple(map(tuple,x['path'])),x['sentence'])]=x
c=collections.Counter();hits=[]
for lid,refs in wanted.items():
 revs={v['revision'] for v in refs.values()};assert len(revs)==1
 k=lid+'_'+next(iter(revs));root=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
 for i,scope in enumerate(root.find('LawBody')):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  for e,path,chain in r.walk(scope):
   rec=refs.get((i,path,e.get('Num')))
   if not rec or e.get('Num')!=rec['sentence']:continue
   phrase=q.own(e)
   if '「' in phrase or '『' in phrase or q.classify(phrase)!=rec['mode']:continue
   c['lists']+=1;parent=chain[-1];tag='Item' if parent.tag=='Paragraph' else 'Subitem1' if parent.tag=='Item' else 'Subitem'+str(int(parent.tag[7:])+1) if parent.tag.startswith('Subitem') else None
   groups=collections.defaultdict(list)
   for x in parent:
    if x.tag!=tag or r.excluded(x):continue
    if any(y.tag in r.TAGS for y in x.iterdescendants()):continue
    s=''.join(''.join(y.itertext()) for y in x if y.tag.endswith('Sentence'))
    s=re.sub(r'\s+','',s)
    if len(s)<5 or re.search(r'前(?:条|項|号)|次(?:条|項|号)|同(?:法|条|項|号)|当該|この(?:条|項|号)|以下|それぞれ|次に掲げる|前各号',s):continue
    groups[s].append(x.get('Num'))
   for phrase,keys in groups.items():
    if len(keys)>1:
     c['duplicate-text-candidates']+=1;hits.append({'law':lid,'title':root.findtext('LawBody/LawTitle'),'revision':k,'scopeIndex':i,'path':path,'mode':rec['mode'],'items':keys,'text':phrase})
(p/'condition-duplicate-summary.json').write_text(json.dumps({'counts':c,'candidates':hits},ensure_ascii=False,indent=2));print(c)
