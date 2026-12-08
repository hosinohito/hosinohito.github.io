"""Generate a provision inventory and conservative same-law reference checks.
Usage: python structure.py archive.zip YYYYMMDD output-directory
"""
import collections,csv,gzip,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
z=zipfile.ZipFile(sys.argv[1]); day=sys.argv[2]; out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')}
chosen={}
for n in z.namelist():
 m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
 if not m:continue
 lid,d,v=m.groups()
 if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
tags={'Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11))}
scopes={'MainProvision','SupplProvision','Appdx','AppdxTable','AppdxStyle','AppdxFig','AppdxFormat','SupplProvisionAppdx','SupplProvisionAppdxTable','SupplProvisionAppdxStyle'}
jp='〇零一二三四五六七八九十百千万０１２３４５６７８９0-9'
dig={c:i for i,c in enumerate('〇一二三四五六七八九')};dig['零']=0
def num(s):
 s=s.translate(str.maketrans('０１２３４５６７８９','0123456789'))
 if s.isdecimal():return int(s)
 if all(c in dig for c in s):return int(''.join(str(dig[c]) for c in s))
 v=total=0
 for c in s:
  if c in dig:v=dig[c]
  elif c in '十百千':total+=(v or 1)*{'十':10,'百':100,'千':1000}[c];v=0
  elif c=='万':total=(total+v or 1)*10000;v=0
  else:raise ValueError(s)
 return total+v
def t(e):return ''.join(e.itertext()) if e is not None else ''
def excluded(e):return e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true'
def emit(f,x):f.write(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n')
rx=re.compile(r'この(?:法律|政令|省令|府令|規則|命令|勅令)の?第(['+jp+r']+)条((?:[のノ]['+jp+r']+)*)(?:第(['+jp+r']+)項)?(?:第(['+jp+r']+)号)?')
counts=collections.Counter(); issues=[]; parse=[]; examples=[]
with gzip.open(out/'provisions.jsonl.gz','wt',encoding='utf8') as pf,gzip.open(out/'references.jsonl.gz','wt',encoding='utf8') as rf:
 for lid,(d,v,n) in sorted(chosen.items()):
  try:r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  except E.XMLSyntaxError:parse.append(lid);continue
  body=r.find('LawBody')
  if body is None:continue
  title=t(body.find('LawTitle')); counts['laws']+=1; paths=collections.Counter(); sibling_counts=collections.Counter(); sentences=[]; labels={}
  def walk(e,scope,path):
   if excluded(e):return
   if e.tag in tags:
    k=e.get('Num')
    if k is not None:
     base=path if e.tag!='Article' else ()
     path=base+((e.tag,k),)
     full=(scope,path)
     paths[full]+=1; sibling_counts[(scope,path,e.getparent())]+=1; counts[e.tag]+=1
     emit(pf,[lid,d+'_'+v,scope,path])
   if e.tag=='Sentence' and path:sentences.append((scope,path,t(e)))
   for child in e:walk(child,scope,path)
  for i,scope in enumerate(body):
   if scope.tag not in scopes:continue
   key=scope.tag+':'+str(i)
   labels[key]=scope.tag
   walk(scope,key,())
  for (scope,path,parent),c in sibling_counts.items():
   if c>1:issues.append([lid,title,d+'_'+v,scope,path,'duplicate',c])
  main=next((s for s in labels if labels[s]=='MainProvision'),None)
  for scope,path,s in sentences:
   if scope!=main:continue # amendment supplementary provisions refer to their own original act
   for m in rx.finditer(s):
    try:
     a='_'.join(str(num(x)) for x in [m[1]]+re.findall(r'[のノ](['+jp+r']+)',m[2]))
     target=(('Article',a),)
     if m[3]:target+=(('Paragraph',str(num(m[3]))),)
     if m[4]:target+=(('Item',str(num(m[4]))),)
    except ValueError:continue
    # An explicit "this law" in supplementary provisions can refer to a main provision.
    # Do not assume unqualified item numbers are in paragraph 1.
    if not main or (m[4] and not m[3]):continue
    status='exists' if paths[(main,target)] else 'absent'
    counts['references_'+status]+=1
    emit(rf,[lid,d+'_'+v,scope,path,main,target,status,m[0]])
    if status=='absent':
     issues.append([lid,title,d+'_'+v,scope,path,'reference',target,m[0],s[max(0,m.start()-60):m.end()+80]])
result={'date':day,'counts':dict(counts),'parse_errors':parse,'issues':issues}
(out/'structure.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print(json.dumps({'counts':counts,'issues':len(issues),'parse_errors':len(parse)},ensure_ascii=False))
