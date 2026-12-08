"""Pack typed reference examples; run after audit.py and resolve.py."""
import json,gzip,base64,sys
from pathlib import Path
p=Path(sys.argv[1]);laws=json.loads(Path(sys.argv[2]).read_text())['laws'];out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
d=json.loads((p/'typed-summary.json').read_text());ids={r[i] for r in d['examples'] for i in (0,2) if r[i]}
d['titles']={k:laws[k]['title'] for k in sorted(ids) if k in laws}
b=base64.b64encode(gzip.compress(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
for i,start in enumerate(range(0,len(b),400000)):(out/f'typed-data-{i}.b64').write_bytes(b[start:start+400000])
print(len(b),len(d['titles']))
