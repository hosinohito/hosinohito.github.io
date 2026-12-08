"""Generate Lean arithmetic certificates for extracted explicit count and total claims."""
import json,math,sys
from pathlib import Path
p=Path(sys.argv[1]);target=Path(sys.argv[2])
a=json.loads((p/'enumerated-counts.json').read_text());b=json.loads((p/'table-totals.json').read_text())
with target.open('w') as f:
 f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
 for i,(x,y,count) in enumerate(a['forms']):
  f.write(f'theorem count{i} : ({x} == {y}) = {str(x==y).lower()} := by decide\n')
 cases=b['examples']+b['mismatches']
 for i,r in enumerate(cases):
  denominator=math.lcm(*(v[1] for v in r['values']+[r['stated']]))
  vs=[a*(denominator//b) for a,b in r['values']];stated=r['stated'][0]*(denominator//r['stated'][1])
  f.write(f'def total{i} : List Int := [{",".join(map(str,vs))}]\n')
  f.write(f'theorem sum{i} : (total{i}.sum == ({stated} : Int)) = {str(r["equal"]).lower()} := by decide\n')
print({'countForms':len(a['forms']),'totalClaims':len(cases)})
