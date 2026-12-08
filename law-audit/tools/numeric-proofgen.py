"""Check rational lower/upper bounds by integer cross multiplication in Lean."""
import json,sys
from pathlib import Path
forms=json.loads(Path(sys.argv[1]).read_text());out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
for i in range(0,len(forms),150):
 vals=forms[i:i+150]
 with open(out/f'Intervals{i//150:04d}.lean','w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\nstructure Bound where\n  ln : Nat\n  ld : Nat\n  hn : Nat\n  hd : Nat\n  lo : Bool\n  ho : Bool\n  empty : Bool\ndetermining_dummy_placeholder\n'.replace('determining_dummy_placeholder\n',''))
  f.write('def check (b : Bound) : Bool := b.ld > 0 && b.hd > 0 && ((b.ln*b.hd > b.hn*b.ld || (b.ln*b.hd == b.hn*b.ld && (b.lo || b.ho))) == b.empty)\n')
  f.write('def forms : List Bound := [\n'+',\n'.join('⟨'+','.join(map(str,v[:4]))+','+','.join(str(bool(x)).lower() for x in v[4:])+'⟩' for v in vals)+']\n')
  f.write('theorem all_checked : forms.all check = true := by decide\n')
print(len(forms))
