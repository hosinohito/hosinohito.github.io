"""Lean checks on the extracted date order (not the natural-language interpretation)."""
import json,sys,subprocess
from pathlib import Path
forms=json.load(open(sys.argv[1]));out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
lean=sys.argv[3]
for i in range(0,len(forms),50):
 batch=forms[i:i+50]
 lines=['import Std','set_option maxRecDepth 10000','set_option maxHeartbeats 1000000']
 for j,(a,b,reverse) in enumerate(batch):
  x=int(a.replace('-',''));y=int(b.replace('-',''))
  lines.append(f'theorem range_{i+j} : {x} {" > " if reverse else " ≤ "} {y} := by decide')
 p=out/f'batch_{i//50:03}.lean';p.write_text('\n'.join(lines)+'\n')
 subprocess.run([lean,str(p)],check=True)
print(f'{len(forms)} forms, {(len(forms)+49)//50} Lean batches passed')
