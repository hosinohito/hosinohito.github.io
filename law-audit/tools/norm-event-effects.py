"""Extract event/state-change and time-window labels missed by action-only parser.
Labels are candidate types, not executable legal rules.
"""
import collections,csv,io,json,re,sys,zipfile,gzip,hashlib
from pathlib import Path
from lxml import etree as E
RX=[(k,re.compile(v+'$')) for k,v in [
 ('qualification-acquisition',r'資格を取得する'),('qualification-cessation',r'資格を喪失する'),('status-definition',r'(?:被保険者|受給権者|加入者)とする'),
 ('payment-suspension',r'(?:支給|給付)を停止する'),('payment-resumption',r'(?:支給|給付)を再開する'),('payment',r'(?:分を|額を|金を|料を)支払う'),
 ('period-start-end',r'始め[、，].{1,200}終(?:る|わる)ものとする'),('period-end',r'終(?:る|わる)ものとする'),
 ('effect-acquisition',r'(?:効力を生じる|効力を生ずる)'),('effect-cessation',r'(?:効力を失う|効力が消滅する)'),
 ('right-acquisition',r'(?:受給権|権利)を取得する'),('right-cessation',r'(?:受給権|権利)を失う')]]
def parse(q):
 s=q.strip().removesuffix('。')
 for k,rx in RX:
  if rx.search(s):
   return {'type':k,'eventTimingMarkers':[x for x in ('翌日','その日','翌月','属する月','まで','から','期月','該当するに至') if x in s],
           'quantifiedListMarker':bool(re.search(r'次の各号|第一号から第.+号まで|いずれか',s))}
def key(lid,scope,path,num,q):return (lid,scope,tuple(map(tuple,path)),num,hashlib.sha256(q.encode()).digest())
def run(z,day,broad):
 old=set()
 for line in gzip.open(broad,'rt'):
  r=json.loads(line);old.add(key(r['law'],r['scopeIndex'],r['path'],r['sentenceNum'],re.sub(r'\s+','',''.join(r['quote']))))
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for name in z.namelist():
  x=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if x:
   lid,d,v=x.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 counts=collections.Counter();summary=collections.Counter();examples=[]
 for lid,(d,v,name) in sorted(chosen.items()):
  root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for scope in root.xpath('LawBody/MainProvision|LawBody/SupplProvision'):
   for s in scope.iter('Sentence'):
    if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in s.iterancestors()):continue
    counts['sentences']+=1;q=re.sub(r'\s+','',''.join(s.itertext()));r=parse(q)
    if not r:continue
    counts['event-labels']+=1;summary[r['type']]+=1
    path=[(x.tag,x.get('Num')) for x in reversed(list(s.iterancestors())) if x.tag in ('Article','Paragraph','Item') or re.fullmatch(r'Subitem[0-9]+',x.tag)]
    counts['previous-marker-match' if key(lid,scope.getparent().index(scope),path,s.get('Num'),q) in old else 'new-surface-record']+=1
    if r['eventTimingMarkers']:counts['timing-marker']+=1
    if r['quantifiedListMarker']:counts['list-marker']+=1
    if lid=='334AC0000000141' and scope.tag=='MainProvision':
     path=[(x.tag,x.get('Num')) for x in reversed(list(s.iterancestors())) if x.tag in ('Article','Paragraph','Item')]
     if path[0][1] in ('7','8','9','18'):examples.append(dict(law=lid,revision=d+'_'+v,path=path,sentence=s.get('Num'),**r))
 return {'laws':len(chosen),'counts':counts,'types':summary,'pensionExamples':examples,'note':'Timing markers and candidate event labels, not resolved dates or legal applicability.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[4]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['types'])
