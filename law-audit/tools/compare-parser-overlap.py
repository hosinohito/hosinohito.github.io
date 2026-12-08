"""Compare two extraction systems at law/article/target granularity (not exact occurrence recall)."""
import gzip,json,collections,sys
from pathlib import Path
p=Path(sys.argv[1])
a={}
for l in gzip.open(p/'typed-refs.jsonl.gz','rt'):
 src,site,dst,k,basis,status,q,ctx=json.loads(l)
 if not dst or not k or status=='unresolved':continue
 a[(src,site[0],dst,tuple(k))]=status
b={};counts=collections.Counter()
for l in gzip.open(p/'joubun-verified-refs.jsonl.gz','rt'):
 src,a0,dst,k,status,q,typ=json.loads(l)
 k=(src,a0,dst,tuple(k))
 b[k]='exists' if status=='exists' else 'absent'
for k in a.keys()&b.keys():counts['same-status' if a[k]==b[k] else 'different-status']+=1
res={'ownDistinct':len(a),'externalDistinct':len(b),'intersection':len(a.keys()&b.keys()),'ownOnly':len(a.keys()-b.keys()),'externalOnly':len(b.keys()-a.keys()),'statuses':counts}
(p/'parser-overlap.json').write_text(json.dumps(res,indent=2));print(res)
