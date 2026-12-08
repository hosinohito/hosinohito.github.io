import zipfile,csv,io,collections,re,json,sys
from lxml import etree as ET
from datetime import date
z=zipfile.ZipFile(sys.argv[1]); today=sys.argv[2] if len(sys.argv)>2 else date.today().strftime('%Y%m%d')
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
by_url={r['本文URL'].rsplit('/',1)[-1]:r for r in rows} # row matched by ID below
row_by_version={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]):r for r in rows}
selected={}; future=set(); versions=0
for n in z.namelist():
 if not n.endswith('.xml'):continue
 parts=n.split('/')[0].split('_')
 if len(parts)!=3 or not re.fullmatch(r'\d{8}',parts[1]):continue
 lid,d,rev=parts;versions+=1
 if d>today or row_by_version.get((lid,d+'_'+rev),{}).get('未施行'):
  future.add(lid);continue
 if lid not in selected or (d,rev)>selected[lid][:2]:selected[lid]=(d,rev,n)
jp='〇零一二三四五六七八九十百千万０１２３４５６７８９0-9'
digits={c:i for i,c in enumerate('〇一二三四五六七八九')};digits['零']=0
def num(s):
 s=s.translate(str.maketrans('０１２３４５６７８９','0123456789'))
 if s.isdecimal():return int(s)
 out=0; v=0
 for c in s:
  if c in digits:v=digits[c]
  elif c in '十百千':out+=(v or 1)*{'十':10,'百':100,'千':1000}[c];v=0
  elif c=='万':out=(out+v or 1)*10000;v=0
  else:return None
 return out+v
article=r'第(['+jp+r']+)条((?:[のノ]['+jp+r']+)*)'
def key(m):
 return '_'.join(str(num(i)) for i in [m[1]]+re.findall(r'[のノ](['+jp+r']+)',m[2]))
same=re.compile(r'この(?:法律|政令|省令|府令|規則|命令|勅令)の'+article)
explicit=re.compile(r'（([^（）]{2,70}(?:法律|政令|省令|府令|勅令|規則|太政官布告)第['+jp+r']+号)）(?:[のノ])?'+article)
def text(e):return ''.join(e.itertext()) if e is not None else ''
def clean(s):return re.sub(r'\s+','',s)
title_ids=collections.defaultdict(set)
for (lid,v),r in row_by_version.items():
 if lid in selected and v==selected[lid][0]+'_'+selected[lid][1]:
  title_ids[clean(r['法令名'])].add(lid)
trie={}
for title,ids in title_ids.items():
 if len(ids)!=1 or not title or len(title)<3:continue
 node=trie
 for c in title[::-1]:node=node.setdefault(c,{})
 node[None]=next(iter(ids))
def named(prefix):
 node=trie; result=None
 for c in prefix[::-1]:
  if c not in node:break
  node=node[c]
  if None in node:result=node[None]
 return result
art_rx=re.compile(article)
laws={}; refs=[]; checks=[]; bad=[]; parse_errors=[]; counts=collections.Counter()
for lid,(d,rev,n) in sorted(selected.items()):
 try:root=ET.fromstring(z.read(n),parser=ET.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
 except Exception as e:parse_errors.append(lid);continue
 body=root.find('LawBody'); main=body.find('MainProvision') if body is not None else None
 title=text(body.find('LawTitle')) if body is not None else lid
 no=text(root.find('LawNum')); arts={}; duplicates=[]
 if main is not None:
  for a in main.xpath('.//Article[not(ancestor::AmendProvision) and not(ancestor::QuoteStruct)]'):
   if a.get('Delete')=='true' or a.get('Hide')=='true':continue
   k=a.get('Num','')
   if k in arts:duplicates.append(k)
   arts[k]=a
 for k in duplicates: checks.append([lid,k,'番号重複','本文の同一条番号'])
 # count paragraphs and sentences, identify references only from main provision and exclude nested quoted amendments.
 ac=len(arts); pc=0; refn=0
 for k,a in arts.items():
  ps=[p for p in a.findall('Paragraph') if p.get('Delete')!='true' and p.get('Hide')!='true'];pc+=len(ps)
  pkeys=collections.Counter(p.get('Num') for p in ps if p.get('Num'))
  for p,c in pkeys.items():
   if c>1:checks.append([lid,k,'番号重複','同一条内の第'+p+'項'])
  for sentence in a.xpath('.//Sentence[not(ancestor::AmendProvision) and not(ancestor::QuoteStruct)]'):
   t=clean(text(sentence))
   for m in same.finditer(t):
    ak=key(m);refs.append((lid,k,lid,ak,t[max(0,m.start()-80):m.end()+60]));refn+=1
   for m in art_rx.finditer(t):
    prefix=t[:m.start()]
    if prefix.endswith(('の','ノ')):prefix=prefix[:-1]
    target=named(prefix)
    if target:refs.append((lid,k,target,key(m),t[max(0,m.start()-80):m.end()+60]));refn+=1
   for m in explicit.finditer(t):
    art=re.match(article,m[0].split('）')[-1].lstrip('のノ'))
    if art:refs.append((lid,k,clean(m[1]),key(art),t[max(0,m.start()-80):m.end()+60]));refn+=1
 laws[lid]={'title':title,'no':no,'type':root.get('LawType',''),'date':d,'rev':rev,'a':ac,'p':pc,'r':refn,'keys':set(arts)}
 counts['articles']+=ac;counts['paragraphs']+=pc
by_no=collections.defaultdict(list)
for lid,l in laws.items():by_no[clean(l['no'])].append(lid)
edges=collections.Counter();stats=collections.Counter(); examples=[]
for src,k,target,ak,snippet in refs:
 ids=[target] if target in laws else by_no[target]
 if len(ids)!=1:stats['unresolved_law']+=1;continue
 dst=ids[0]; edges[src,dst]+=1
 if ak in laws[dst]['keys']:stats['exists']+=1
 else:
  stats['missing_article']+=1
  examples.append([src,k,dst,ak,snippet])
for l in laws.values():del l['keys']
data={'asOf':today,'lawCount':len(laws),'versions':versions,'futureOnly':len(future-set(selected)),'parseErrors':parse_errors,'articles':counts['articles'],'paragraphs':counts['paragraphs'],'references':len(refs),'status':dict(stats),'laws':laws,'edges':[[a,b,n] for (a,b),n in edges.items() if a!=b],'checks':checks,'candidates':examples}
open('law-audit.json','w',encoding='utf-8').write(json.dumps(data,ensure_ascii=False,separators=(',',':')))
print({k:v for k,v in data.items() if k not in ('laws','edges','checks','candidates')});print('edges',len(data['edges']),'checks',len(checks),'candidates',len(examples));print(examples[:3])
# Write compact static-site payload, encoded as gzip/base64 for easy distribution.
import gzip,base64
ids={k:i for i,k in enumerate(laws)}
compact={k:v for k,v in data.items() if k not in ('laws','edges','checks','candidates')}
compact['laws']=[[k,l['title'],l['type'],l['date'],l['rev'],l['a'],l['p'],l['r'],l['no']] for k,l in laws.items()]
compact['edges']=[[ids[a],ids[b],n] for a,b,n in data['edges']]
compact['checks']=[[ids[a],k,t,d] for a,k,t,d in checks]
compact['candidates']=[[ids[a],k,ids[b],ak,t] for a,k,b,ak,t in examples]
encoded=base64.b64encode(gzip.compress(json.dumps(compact,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
# Run from the directory where the site data files should be written.
mid=((len(encoded)+7)//8)*4
for i,part in enumerate((encoded[:mid],encoded[mid:])):open(f'data-{i}.b64','wb').write(part)
