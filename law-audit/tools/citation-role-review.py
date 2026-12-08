"""Source-checked citation role markers and conservative defined-term target selection."""
import collections,gzip,hashlib,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def compact(s):return re.sub(r'\s+','',s)
# Only immediate connectors; no inference from a distant predicate.
MARKERS=[('definition-or-provision','に規定する'),('enumeration','に掲げる'),('procedure','の規定による'),('procedure','の規定により'),('application','の規定を適用'),('incorporation','の規定を準用'),('incorporation','を準用'),('exception','の規定にかかわらず'),('exception','にかかわらず'),('delegation','の規定に基づく'),('delegation','の規定に基づき'),('rule-reference','の規定')]
MARKERS.sort(key=lambda x:-len(x[1]))
TERM_BOUNDARY=re.compile(r'^(?:$|[、。）」・、（]|(?:を|が|は|に|の|と|で|及び|又は|若しくは|並びに))')
def role(tail):
 for k,m in MARKERS:
  if tail.startswith(m):return k,m
 return 'other',''
def select(tail,rows):
 # Scope candidates are pre-filtered to the referenced structural unit.
 hits=[]
 for r in rows:
  term=r.get('columnTerm')
  if term and tail.startswith(term) and TERM_BOUNDARY.match(tail[len(term):]):hits.append((term,r['sourceId']))
 return hits
def run(z,inv,refs,deps,out):
 inventory={r['sourceId']:r for r in rows(inv)}
 children={r['to'] for r in rows(deps)}
 targets=collections.defaultdict(list)
 for r in inventory.values():
  if '/MainProvision/' not in r['xmlPath']:continue
  p=tuple(x[1] for x in r['path']);tags=tuple(x[0] for x in r['path'])
  if r.get('columnTerm'):
   for n in range(1,min(len(p),3)+1):
    if tags[:n]==('Article','Paragraph','Item')[:n]:targets[(r['law'],p[:n])].append(r)
 c=collections.Counter();byrole=collections.Counter();examples=[];last=None
 with gzip.open(out,'wt') as f:
  for r in rows(refs):
   if r['kind'] not in ('exact-name','law-number') or r['sourceLaw']==r['targetLaw']:continue
   c['external-references']+=1
   key=r['sourceLaw']+'_'+r['sourceRevision']
   if key!=last:
    root=E.fromstring(z.read(key+'/'+key+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));last=key
   hit=root.xpath(r['sourceXmlPath'])
   if len(hit)!=1:raise ValueError('source not unique')
   q=compact(''.join(hit[0].itertext()));start,end=r['offset'],r['end']
   if hashlib.sha256(q.encode()).hexdigest()!=r['textHash'] or q[start:end]!=r['reference']:raise ValueError('source mismatch')
   marker,connector=role(q[end:])
   byrole[marker]+=1
   source=r['sourceId']
   sourceclass='surface' if source in inventory else 'structural-dependency' if source in children else 'unclassified'
   c['source-'+sourceclass]+=1
   selected=[]
   if marker=='definition-or-provision' and r['status']=='exists':
    eligible=targets.get((r['targetLaw'],tuple(r['targetPath'] or ())),[])
    selected=select(q[end+len(connector):],eligible)
    if eligible:c['definition-column-structural-candidate']+=1
    if len(selected)==1:c['unique-defined-term-match']+=1
    elif selected:c['ambiguous-defined-term-match']+=1
   row={**r,'roleMarker':marker,'connector':connector,'sourceClass':sourceclass,'definedTermCandidates':selected}
   f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
   if len(selected)==1 and len(examples)<20:examples.append(row)
 return {'counts':c,'roleMarkers':byrole,'examples':examples,'note':'Exact XML source/offset/hash verified; immediate connective role is a surface marker, not legal interpretation. Defined-term matching requires a unique two-column term within the cited target unit and a lexical boundary; it remains a semantic candidate.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),*sys.argv[2:6]);Path(sys.argv[6]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['roleMarkers'])
