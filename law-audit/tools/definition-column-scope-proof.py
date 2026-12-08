"""Generate Lean checks for disjoint source-derived paragraph-scope masks."""
import json,sys
from pathlib import Path
r=json.load(open(sys.argv[1]));p=Path(sys.argv[2]);p.mkdir(exist_ok=True)
for off in range(0,len(r['proofPairs']),20):
 lines=['import Lean','set_option maxRecDepth 100000','set_option maxHeartbeats 0']
 for i,row in enumerate(r['proofPairs'][off:off+20],off):
  lines.append(f"theorem scope_{i} : Nat.land {row['left']} {row['right']} = 0 := by native_decide")
 (p/f'Scope{off//20:03}.lean').write_text('\n'.join(lines)+'\n')
print(len(r['proofPairs']))
