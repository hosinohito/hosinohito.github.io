"""Extract explicit or sentence-leading references to numbered attached tables.
Scope: main provisions only; appendix table title labels, not semantic cell references.
"""
import collections,csv,gzip,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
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
LABEL=r'別表(?:第)?(['+J+r']+)(?:号)?((?:[のノ]['+J+r']+)*)'
name=re.compile('^'+LABEL)
oldname=re.compile(r'^第(['+J+r']+)表')
ref=re.compile('^(?:この(?:法律|政令|省令|府令|規則|命令)の?)?'+LABEL)
TAGS={'Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11))}
def text(e):return re.sub(r'\s+','', ''.join(e.itertext()))
def key(m):return '_'.join(str(num(s)) for s in [m[1],*re.findall(r'[のノ](['+J+r']+)',m[2])])
def walk(e,path=()):
 if e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true':return
 if e.tag in TAGS:path=path+((e.tag,e.get('Num')),)
 if e.tag=='Sentence' and path and e.getparent().tag in {'ParagraphSentence','ItemSentence',*(f'Subitem{i}Sentence' for i in range(1,11))}:yield path,e
 for c in e:yield from walk(c,path)
def scan(r):
 body=r.find('LawBody');main=body.find('MainProvision')
 if main is None:return {},[]
 labels=collections.defaultdict(list);unnumbered=[]
 for i,e in enumerate(body):
  if e.tag not in ('Appdx','AppdxTable','AppdxStyle','AppdxFig','AppdxFormat') or e.get('Delete')=='true' or e.get('Hide')=='true':continue
  t=e.find(e.tag+'Title')
  if t is None:continue
  q=text(t);m=name.match(q)
  if m:labels[key(m)].append((i,q))
  elif e.tag=='AppdxTable' and (old:=oldname.match(q)):labels[str(num(old[1]))].append((i,q))
  elif q in ('別表','別表（関係）'):unnumbered.append((i,q))
 results=[]
 for path,e in walk(main):
  q=text(e);m=ref.match(q)
  if not m:continue
  k=key(m);c=labels[k] if k in labels else []
  # A trailing の項 may split the numeral chain into table and row labels.
  tail=q[m.end():]
  row_context=(tail.startswith(('の項','の表','から')) or bool(re.match(r'^(?:及び|又は|若しくは|並びに|、)['+J+r']+(?:[のノ]['+J+r']+)*の項',tail))) and '_' in k
  if row_context:
   pieces=k.split('_');choices=[(k2,labels[k2]) for n in range(1,len(pieces)) if (k2:='_'.join(pieces[:n])) in labels]
   if len(choices)==1 and not c:k,c=choices[0];status='table-only-row-unresolved'
   else:status='row-scope-ambiguous'
  else:status='exists' if len(c)==1 else 'ambiguous' if c else 'absent-candidate'
  if not c and len(unnumbered)==1 and not labels:
   k,c='unnumbered',unnumbered;status='table-only-row-unresolved'
  results.append({'path':path,'sentence':e.get('Num'),'quote':q,'reference':m[0],'key':k,'targets':c,'status':status})
 return dict(labels),results
def run():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
 future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 counts=collections.Counter();samples=collections.defaultdict(list)
 with gzip.open(out/'annex-refs.jsonl.gz','wt',encoding='utf8') as f:
  for lid,(d,v,n) in sorted(chosen.items()):
   r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   labels,records=scan(r);counts['numbered-tables']+=sum(map(len,labels.values()))
   for rec in records:
    rec.update(law=lid,revision=d+'_'+v,title=r.findtext('LawBody/LawTitle'));k=rec['status'];counts[k]+=1
    if len(samples[k])<10:samples[k].append(rec)
    f.write(json.dumps(rec,ensure_ascii=False)+'\n')
 result={'asOf':day,'laws':len(chosen),'counts':counts,'samples':samples}
 (out/'annex-refs-summary.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 print(json.dumps(counts,ensure_ascii=False))
if __name__=='__main__':run()
