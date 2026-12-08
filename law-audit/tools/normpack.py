"""Package the mechanical rule classification for the static explorer."""
import base64,gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1]);d=json.loads((p/'norms-summary.json').read_text())
b=base64.b64encode(gzip.compress(json.dumps(d,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
m=((len(b)+7)//8)*4
for i,v in enumerate((b[:m],b[m:])):(p/f'norm-data-{i}.b64').write_bytes(v)
print(len(b))
