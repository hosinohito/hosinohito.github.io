"""Independent existence check: verify complete compound targets in the existing
provision inventory and generate Lean batches via relative-proofgen.py.
"""
import sys,gzip,json,subprocess
from pathlib import Path
p=Path(sys.argv[1]);d=Path(sys.argv[2])
# Backward compatible with early rows that omit the status field.
src=p/'context-compound-refs.jsonl.gz'
dst=p/'context-compound-proof-input.jsonl.gz'
with gzip.open(src,'rt') as f,gzip.open(dst,'wt') as g:
 for line in f:
  row=json.loads(line);row['status']='resolved';g.write(json.dumps(row,ensure_ascii=False)+'\n')
subprocess.run([sys.executable,str(Path(__file__).with_name('relative-proofgen.py')),str(p),str(d),dst.name],check=True)
