"""Extract surface-form typed legal norms, with source provenance and explicit uncertainty.
Usage: python norms.py archive.zip YYYYMMDD output-directory.
"""
import csv,collections,gzip,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
z=zipfile.ZipFile(sys.argv[1]);today=sys.argv[2];out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
for n in z.namelist():
 m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
 if not m:continue
 lid,d,v=m.groups()
 if d<=today and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
def txt(e):return ''.join(e.itertext()) if e is not None else ''
def walk(e,path=()):
 if e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true':return
 if e.tag in {'Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11))}:path=path+((e.tag,e.get('Num','')),)
 yield e,path
 for c in e:yield from walk(c,path)
# Markers are mutually exclusive by most-specific precedence. Do not claim semantic interpretation.
rules=[
 ('penalty',r'(?:刑|拘禁刑|懲役|禁錮|罰金|科料|過料)(?:に処する|に処せられる|を科する|に処す)'),
 ('exemption',r'(?:義務|責任|納付|支払|適用|許可|届出)を免(?:ずる|れる)|(?:適用しない|適用されない|することを要しない|しなくてもよい|する必要がない)'),
 ('prohibition',r'(?:してはならない|てはならない|してはならぬ|してはならず|してはならな[いく])'),
 ('inability',r'(?:することができない|することを得ない)'),
 ('duty',r'(?:しなければならない|なければならない|するものとする|すべきものとする|を要する|することを要する)'),
 ('effort',r'(?:するよう努めなければならない|するように努めるものとする|するよう努めるものとする)'),
 ('right',r'(?:権利を有する|請求権を有する|権利を取得する|請求する権利がある)'),
 ('permission',r'(?:することができる|することを得る|してもよい|することを妨げない)'),
 ('effect',r'(?:とみなす|と推定する|効力を生ずる|効力を失う|無効とする|無効である|を準用する)'),
 ('definition',r'(?:をいう|を意味する|とは、[^。]{1,300}である)'),
]
compiled=[(k,re.compile(v+r'(?=[。．、；]|$)')) for k,v in rules]
def classify(s):
 # Effort duties distinguished from strict duties.
 if re.search(r'(?:するよう(?:に)?努めなければならない|するよう(?:に)?努めるものとする)(?:。|$)',s):return 'effort',None
 hits=[]
 for k,rx in compiled:
  for m in rx.finditer(s):hits.append((m.end(),len(m[0]),k,m))
 if not hits:return None,None
 _,_,k,m=max(hits,key=lambda x:(x[0],x[1]));return k,m
def parts(s):
 # Extract literal clauses only; preserve full sentence and mark ambiguous.
 condition=None; actor=None; action=None; exception=None
 if s.startswith('ただし、'):exception=s
 elif 'ただし、' in s:exception=s[s.index('ただし、'):]
 q=s[:s.index('ただし、')] if 'ただし、' in s and not s.startswith('ただし、') else s
 # scope markers as source strings, not a parsed logical formula
 m=re.match(r'(.{1,300}?(?:場合|とき|ときであつて|場合において|場合に限り)(?:は|には|においては)?)[、，](.+)',q)
 if m:condition=m[1];q=m[2]
 m=re.match(r'([^、。]{1,100}?[はが])[、，](.+)',q)
 if m:actor=m[1];action=m[2]
 return actor,condition,action,exception
counts=collections.Counter();perlaw={};samples=collections.defaultdict(list);flag=collections.Counter();total=0
with gzip.open(out/'norms.jsonl.gz','wt',encoding='utf8') as f:
 for lid,(d,v,n) in sorted(chosen.items()):
  root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody')
  if body is None:continue
  title=txt(body.find('LawTitle'));local=collections.Counter()
  for si,scope in enumerate(body):
   if scope.tag not in ('MainProvision','SupplProvision'):continue
   for e,path in walk(scope):
    if e.tag!='Sentence' or not path:continue
    s=txt(e);total+=1;k,m=classify(s)
    if not k:continue
    actor,cond,action,exc=parts(s)
    if s.startswith('ただし、'):flag['exception_sentence']+=1
    if cond:flag['explicit_condition']+=1
    if actor:flag['explicit_actor_candidate']+=1
    if exc:flag['explicit_exception']+=1
    # an authority candidate is a permission with a named public authority as the explicit subject.
    if k=='permission' and actor and re.search(r'大臣|長官|知事|委員会|市町村長|裁判所|行政庁',actor):k='power_candidate'
    rec={'law':lid,'revision':d+'_'+v,'scope':scope.tag,'scopeIndex':si,'amendLawNum':scope.get('AmendLawNum'),'path':path,'sentenceNum':e.get('Num'),'normType':k,'quote':s,'actorCandidate':actor,'conditionCandidate':cond,'actionCandidate':action,'exceptionQuote':exc}
    f.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n');counts[k]+=1;local[k]+=1
    if len(samples[k])<12:samples[k].append(dict(rec,title=title))
  if local:perlaw[lid]=[title,dict(local)]
result={'asOf':today,'laws':len(chosen),'sentences':total,'counts':dict(counts),'markers':dict(flag),'perlaw':perlaw,'samples':samples}
(out/'norms-summary.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print(json.dumps({'laws':len(chosen),'sentences':total,'counts':counts,'markers':flag},ensure_ascii=False))
