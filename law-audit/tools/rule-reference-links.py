"""Conservative citation-to-rule joins. No inferred semantic dependence."""
import collections,gzip,hashlib,json,re,sys
from pathlib import Path
def digest(q):return hashlib.sha256(re.sub(r'\s+','',q).encode()).hexdigest()
def pkey(path):return tuple(tuple(x) for x in path)
def rows(path):
 with gzip.open(path,'rt') as f:
  for line in f:yield json.loads(line)
def link(inventory,typed,context,output):
 exact=collections.defaultdict(list); legacy=collections.defaultdict(list)
 for r in rows(inventory):
  path=pkey(r['path']); k=(r['law'],r['revision'],r['scopeIndex'],path,r['textHash'])
  exact[k].append(r['sourceId'])
  if path and path[0][0]=='Article':
   nums=tuple(x[1] for x in path);legacy[(r['law'],nums,r['textHash'])].append(r['sourceId'])
   # A citation may designate the entire article or paragraph containing several candidates.
   # Do not attach individual rules across possible supplementary/main scope ambiguity.
 c=collections.Counter()
 with gzip.open(output,'wt') as out:
  for r in rows(typed):
   lid,src,tid,dst,kind,status,ref,q=r
   if kind not in ('exact-name','law-number') or lid==tid:continue
   c['external-reference-records']+=1
   matches=legacy.get((lid,tuple(src),digest(q)),[])
   if len(matches)!=1:
    c['external-no-exact-candidate' if not matches else 'external-ambiguous-candidate']+=1;continue
   c['external-linked-source']+=1;c['external-status-'+status]+=1
   out.write(json.dumps(dict(sourceId=matches[0],sourceLaw=lid,targetLaw=tid,targetPath=dst,reference=ref,kind=kind,status=status),ensure_ascii=False)+'\n')
  for path in context:
   for r in rows(path):
    c['context-reference-records']+=1
    m=exact.get((r['law'],r['revision'],r['scopeIndex'],pkey(r['path']),digest(r['quote'])),[])
    if len(m)!=1:
     c['context-no-exact-candidate' if not m else 'context-ambiguous-candidate']+=1;continue
    c['context-linked-source']+=1
    out.write(json.dumps(dict(sourceId=m[0],sourceLaw=r['law'],targetLaw=r['law'],targetPath=r['target'],reference=r['reference'],kind='context',status=r.get('status','resolved-candidate')),ensure_ascii=False)+'\n')
 return dict(counts=c,note='Unique source candidate matched by exact normalized sentence hash and structural path; legacy external records lack revision/scope so unique matching is necessary, not sufficient for semantic identity. Target path remains citation locator, not a legal-rule dependency.')
if __name__=='__main__':
 r=link(sys.argv[1],sys.argv[2],sys.argv[3:-2],sys.argv[-2]);Path(sys.argv[-1]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
