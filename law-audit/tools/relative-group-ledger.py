"""Add multi-target relative reference expressions and boundary cases to the canonical ledger."""
import collections,gzip,importlib.util,json,sys,zipfile
from pathlib import Path
from lxml import etree as E
def load(n):
 s=importlib.util.spec_from_file_location(n,Path(__file__).with_name(n+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
u=load('unified-citation-ledger');h=load('historical-citation-context');f=load('finalize-citation-ledger')
def run(z,src,groups,out):
 by=collections.defaultdict(list);extra={};unresolved=[];c=collections.Counter()
 for r in u.rows(groups):by[(r['law'],r['revision'])].append(r);c['input-occurrences']+=1
 for (law,rev),rs in sorted(by.items()):
  k=law+'_'+rev;root=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));idx=collections.defaultdict(list)
  for si,scope in enumerate(root.find('LawBody')):
   if scope.tag not in ('MainProvision','SupplProvision'):continue
   for e in scope.iter('Sentence'):
    if u.excluded(e):continue
    path=u.pkey([(x.tag,x.get('Num','')) for x in reversed(list(e.iterancestors())) if x.tag in u.TAGS])
    idx[(si,path,u.compact(''.join(e.itertext())))].append(e)
  for r in rs:
   q=u.compact(r['quote']);hits=idx[(r['scopeIndex'],u.pkey(r['path']),q)];ref=r['reference']
   if len(hits)!=1 or not q.startswith(ref):
    reason='source-not-unique' if len(hits)>1 else 'source-unmatched'
    c[reason]+=1;unresolved.append(dict(reason=reason,raw=r));continue
   e=hits[0];xp=e.getroottree().getpath(e);sid=u.sha(law+'|'+rev+'|'+xp);key=(sid,0,len(ref));t=dict(scopeIndex=r['scopeIndex'],paths=r['targets'])
   ev=dict(family='relative-group',status=r['status'],targetLaw=law,target=t)
   row=dict(sourceId=sid,sourceLaw=law,sourceRevision=rev,sourceXmlPath=xp,offset=0,end=len(ref),reference=ref,textHash=u.sha(q),evidence=[ev])
   status,marks=h.evidence(q,0,len(ref))
   if status:row['historicalContext']={'status':status,'markers':marks}
   assert key not in extra
   extra[key]=row;c['located-'+r['status']]+=1;c['target-edges']+=len(r['targets'])
 with gzip.open(out,'wt') as o:
  def emit(row):
   row['reviewState']=f.state(row,row.get('historicalContext'));c['review-'+row['reviewState']]+=1;c['merged-occurrences']+=1;c['merged-evidence']+=len(row['evidence']);o.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
  for row in u.rows(src):
   key=(row['sourceId'],row['offset'],row['end'])
   if key in extra:
    r=extra.pop(key);assert all(row[k]==r[k] for k in ('reference','sourceXmlPath','textHash'));row['evidence']+=r['evidence'];c['merged-existing-span']+=1
    if 'historicalContext'in r:row['historicalContext']=r['historicalContext']
   emit(row)
  c['new-spans']=len(extra)
  for row in extra.values():emit(row)
 with gzip.open(out+'.unresolved.gz','wt') as o:
  for r in unresolved:o.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
 return {'counts':c,'note':'A single plural expression has multiple target paths. Preserve it as one source span; target edges are not source occurrence counts. Bounds/unlocated sources are retained and not semantic errors.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),*sys.argv[2:5]);Path(sys.argv[5]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
