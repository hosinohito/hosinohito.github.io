"""Conservative typed reference extraction; preserve source quote and resolution basis."""
import hashlib,csv,collections,gzip,io,json,re,sys,zipfile
from lxml import etree as E
from pathlib import Path
def compact(s):return re.sub(r'\s+','',s)
def txt(e):return ''.join(e.itertext()) if e is not None else ''
J='〇零一二三四五六七八九十百千万０１２３４５６７８９0-9'
D={c:i for i,c in enumerate('〇一二三四五六七八九')};D['零']=0
def num(s):
 s=s.translate(str.maketrans('０１２３４５６７８９','0123456789'))
 if s.isdecimal():return int(s)
 if all(c in D for c in s):return int(''.join(str(D[c]) for c in s))
 v=total=0
 for c in s:
  if c in D:v=D[c]
  elif c in '十百千':total+=(v or 1)*{'十':10,'百':100,'千':1000}[c];v=0
  elif c=='万':total=(total+v or 1)*10000;v=0
  else:raise ValueError(s)
 return total+v
A=r'第(['+J+r']+)条((?:[のノ]['+J+r']+)*)(?:第(['+J+r']+)項)?(?:第(['+J+r']+)号)?'
N=r'（([^（）]{2,80}(?:法律|政令|省令|府令|勅令|規則|太政官布告)第['+J+r']+号)）(?:の)?'
ART=re.compile(A); EX=re.compile(N+A); SELF=re.compile(r'この(?:法律|政令|省令|府令|規則|命令|勅令)(?:の)?'+A)
REL=re.compile(r'(前|次|同)(条|項|号)')
def path(groups):
 a,b,p,i=groups
 return tuple(['_'.join(str(num(x)) for x in [a]+re.findall(r'[のノ](['+J+r']+)',b))]+([str(num(p))] if p else [])+([str(num(i))] if i else []))
def safe_path(m,offset=0):
 g=m.groups()[offset:offset+4]
 if g[3] and not g[2]:return None
 return path(g)
def walk(e):
 if e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true':return
 yield e
 for c in e:yield from walk(c)
z=zipfile.ZipFile(sys.argv[1]); day=sys.argv[2]; out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')}
chosen={}
for n in z.namelist():
 m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
 if not m:continue
 lid,d,v=m.groups()
 if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
def root(n):return E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
laws={};nos=collections.defaultdict(set);titles=collections.defaultdict(set)
for lid,(d,v,n) in sorted(chosen.items()):
 r=root(n);body=r.find('LawBody');lt=body.find('LawTitle');title=txt(lt);no=compact(txt(r.find('LawNum')))
 main=body.find('MainProvision');keys=set(); order=[]
 if main is not None:
  for a in walk(main):
   if a.tag!='Article':continue
   k=a.get('Num')
   if not k:continue
   keys.add((k,));order.append(k)
   for p in a.findall('Paragraph'):
    if p.get('Delete')=='true' or p.get('Hide')=='true':continue
    pk=p.get('Num')
    if not pk:continue
    keys.add((k,pk))
    for i in p.findall('Item'):
     if i.get('Delete')=='true' or i.get('Hide')=='true':continue
     if i.get('Num'):keys.add((k,pk,i.get('Num')))
 laws[lid]=(title,d+'_'+v,keys,order);nos[no].add(lid)
 for title2 in (title,lt.get('Abbrev','') if lt is not None else ''):
  if len(title2)>=3:titles[compact(title2)].add(lid)
# Exact title at a conservative delimiter; do not match suffix inside another title.
trie={}
for title,ids in titles.items():
 if len(ids)!=1:continue
 node=trie
 for c in title[::-1]:node=node.setdefault(c,{})
 node[None]=(next(iter(ids)),title)
def title_end(prefix):
 prefix=prefix.rstrip('のノ');node=trie;res=None
 for c in prefix[::-1]:
  if c not in node:break
  node=node[c]
  if None in node:res=node[None]
 if res:
  lid,title=res;before=prefix[:-len(title)]
  if not before or before[-1] in '、。；：（）「」及び又は並びに若しくは':return lid
 return None
counts=collections.Counter();examples=[];keys_by_law={}
with gzip.open(out/'canonical-typed-refs.jsonl.gz','wt',encoding='utf8') as f:
 for lid,(d,v,n) in sorted(chosen.items()):
  r=root(n);main=r.find('LawBody/MainProvision')
  if main is None:continue
  for a in walk(main):
   if a.tag!='Article':continue
   ak=a.get('Num');order=laws[lid][3]
   for p in a.findall('Paragraph'):
    if p.get('Delete')=='true' or p.get('Hide')=='true':continue
    pk=p.get('Num');source=(ak,pk)
    for s in walk(p):
     if s.tag!='Sentence':continue
     q=compact(txt(s));found=[];covered=[]
     for m in EX.finditer(q):
      ids=nos[compact(m[1])];target=next(iter(ids)) if len(ids)==1 else None
      found.append((m,target,safe_path(m,1),'law-number'));covered.append(m.span())
     for m in SELF.finditer(q):
      found.append((m,lid,safe_path(m),'explicit-self'));covered.append(m.span())
     for m in ART.finditer(q):
      if any(a<=m.start()<b for a,b in covered):continue
      target=title_end(q[:m.start()])
      if target:found.append((m,target,safe_path(m),'exact-name'))
     # Relative references are only resolved if adjacent Arabic-numbered sibling exists.
     # "同条" requires discourse context and is deliberately not guessed.
     for m in REL.finditer(q):
      if m[1]=='同':continue
      # Prior/following article can refer to another act after an external citation.
      if m[2]=='条' and m.start()==0 and ak in order:
       idx=order.index(ak)+(-1 if m[1]=='前' else 1)
       if 0<=idx<len(order):found.append((m,lid,(order[idx],),'relative-article-leading'))
     for m,target,k,basis in found:
      status='unresolved' if not target or not k else 'exists' if k in laws[target][2] else 'absent'
      counts[basis+'_'+status]+=1
      xpath=s.getroottree().getpath(s)
      sid=hashlib.sha256((lid+'|'+d+'_'+v+'|'+xpath).encode()).hexdigest()
      rec=dict(sourceId=sid,sourceLaw=lid,sourceRevision=d+'_'+v,sourceXmlPath=xpath,targetLaw=target,targetPath=k,kind=basis,status=status,reference=m[0],offset=m.start(),end=m.end(),textHash=hashlib.sha256(q.encode()).hexdigest())
      f.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n')
      if status!='exists':examples.append(rec)
result={'counts':dict(counts),'lawCount':len(laws),'examples':examples,'date':day}
(out/'canonical-typed-summary.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print(json.dumps({'counts':counts,'lawCount':len(laws),'candidates':len(examples)},ensure_ascii=False))
