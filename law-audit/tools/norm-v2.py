"""Conservative typed rules retaining top-level condition, actor, action and exception.
Not general Japanese interpretation. Exact common suru-action forms permit comparison.
"""
import collections,csv,gzip,io,json,re,sys,zipfile,importlib.util
from pathlib import Path
from lxml import etree as E
spec=importlib.util.spec_from_file_location('a',Path(__file__).with_name('annex-refs.py'));a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
OPEN={'（':'）','(' :')','「':'」','『':'』','［':'］','【':'】','〔':'〕'}
def split_top(q):
 pieces=[];stack=[];start=0
 for i,c in enumerate(q):
  if c in OPEN:stack.append(OPEN[c])
  elif stack and c==stack[-1]:stack.pop()
  elif not stack and c in '、，':pieces.append(q[start:i]);start=i+1
 return pieces+[q[start:]],not stack
RULES=[('effort',r'するよう(?:に)?努め(?:なければならない|るものとする)$'),('duty',r'しなければならない$'),('prohibition',r'してはならない$'),('permission',r'することができる$'),('inability',r'することができない$'),('duty',r'するものとする$'),('exemption',r'することを要しない$')]
RX=[(k,re.compile(r)) for k,r in RULES]
COND=re.compile(r'(?:場合(?:において|に限り|を除き|には|は)?|とき(?:において|に限り|を除き|には|は)?|際(?:には|は)?|にあ[っつ]ては|に当[たつっ]ては|限り)$')
DEICTIC=re.compile(r'前(?:条|項|号)|次(?:条|項|号)|同(?:法|条|項|号)|当該|この(?:条|項|号)|以下|それぞれ|次に掲げる|前各号')
def parse(q):
 q=q.strip().removesuffix('。')
 parts,balanced=split_top(q)
 if not balanced:return None
 if any(x.startswith(('ただし','但し')) for x in parts):return None
 modal=None
 tail=parts[-1]
 for k,rx in RX:
  m=rx.search(tail)
  if m:
   modal=k;stem=tail[:m.start()];break
 if modal is None or not stem:return None
 # Mark conditions and subject using top-level punctuation. If ambiguous, leave subject missing.
 conditions=[];actor=None;others=[]
 for x in parts[:-1]:
  if not x:continue
  if COND.search(x):conditions.append(x);continue
  if actor is None and x.endswith(('は','が')) and not x.endswith(('には','では','については','としては','にあつては')):actor=x[:-1];continue
  others.append(x)
 action='、'.join(others+[stem+'する'])
 return {'type':modal,'actor':actor,'conditions':conditions,'action':action,'deictic':bool(DEICTIC.search((actor or '')+action+''.join(conditions))),
         'parseMode':'explicit-subject' if actor else 'subject-unresolved','otherModal':bool(re.search(r'しなければならず|してはならず|しなければならない|してはならない|することができる|することができ、',action))}
def walk(e,path=()):
 if e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true':return
 if e.tag in a.TAGS:path=path+((e.tag,e.get('Num')),)
 if e.tag=='Sentence' and path and e.getparent().tag in {'ParagraphSentence','ItemSentence',*(f'Subitem{i}Sentence' for i in range(1,11))}:yield path,e
 for c in e:yield from walk(c,path)
def scan(root):
 body=root.find('LawBody')
 for si,scope in enumerate(body):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  for p,e in walk(scope):
   q=a.text(e);r=parse(q)
   if not r:continue
   # XML proviso sibling group means exception exists, even if the exception is not lexical.
   has_proviso=any(x.get('Function')=='proviso' for x in e.getparent() if x.tag=='Sentence')
   r.update(scope=scope.tag,scopeIndex=si,path=p,sentence=e.get('Num'),quote=q,hasProviso=has_proviso)
   yield r
def conflicts(rows):
 groups=collections.defaultdict(list)
 for r in rows:
  if r['type'] not in ('duty','prohibition') or not r['actor'] or r['deictic'] or r['hasProviso'] or r['otherModal']:continue
  groups[(r['scopeIndex'],r['actor'],r['action'])].append(r)
 for rs in groups.values():
  ds=[r for r in rs if r['type']=='duty'];ps=[r for r in rs if r['type']=='prohibition']
  for d in ds:
   for p in ps:
    if d['conditions']==p['conditions'] or not d['conditions'] or not p['conditions']:
     yield {'duty':d,'prohibition':p,'basis':'same-explicit-actor-action-and-conditions' if d['conditions']==p['conditions'] else 'one-condition-omitted'}
def run():
 z=zipfile.ZipFile(sys.argv[1]); day=sys.argv[2];out=Path(sys.argv[3])
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
 future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 c=collections.Counter();samples=collections.defaultdict(list);candidates=[]
 with gzip.open(out/'norm-v2.jsonl.gz','wt',encoding='utf8') as f:
  for lid,(d,v,n) in sorted(chosen.items()):
   root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   records=list(scan(root));title=root.findtext('LawBody/LawTitle')
   for r in records:
    r.update(law=lid,revision=d+'_'+v,title=title);c[r['type']]+=1
    if r['actor']:c['explicit-actor']+=1
    if r['conditions']:c['explicit-conditions']+=1
    if r['hasProviso']:c['proviso']+=1
    if r['otherModal']:c['mixed-modal']+=1
    if len(samples[r['type']])<5:samples[r['type']].append(r)
    f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
   candidates.extend(conflicts(records))
 res={'asOf':day,'laws':len(chosen),'counts':c,'samples':samples,'candidates':candidates}
 (out/'norm-v2-summary.json').write_text(json.dumps(res,ensure_ascii=False,separators=(',',':')),encoding='utf8');print(c,'candidates',len(candidates))
if __name__=='__main__':run()
