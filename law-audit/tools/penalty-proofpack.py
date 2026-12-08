"""Prepare scoped penalty target records for relative-proofgen.py."""
import gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1]);n=0
with gzip.open(p/'penalty-targets.jsonl.gz','wt') as w:
 for src in ('penalty-links.jsonl.gz','penalty-list-links.jsonl.gz'):
  for line in gzip.open(p/src,'rt'):
   r=json.loads(line)
   if r['status']!='target-exists':continue
   s,i=r['scope'].split(':');r.update(scope=s,scopeIndex=int(i),status='resolved');w.write(json.dumps(r,ensure_ascii=False)+'\n');n+=1
print(n)
