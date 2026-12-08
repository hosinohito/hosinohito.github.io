"""Generate Lean Boolean/temporal definitions from the reviewed typed rule IR.
Proof statements are independent invariants; money/rational fragment uses separate proof.
"""
import json,sys
from pathlib import Path
def name(x):return x.replace('-','_')
def expr(e):
 k,*a=e
 if k=='var':return 'v_'+name(a[0])
 if k=='const':
  if a[0]=='bool':return 'true' if a[1] else 'false'
  if a[0] in ('int','day','month') and a[1]>=0:return str(a[1])
  raise ValueError('unsupported constant')
 xs=[expr(x) for x in a]
 if k in ('all','any'):return '('+(' && ' if k=='all' else ' || ').join(xs)+')'
 if k=='not':return '(!'+xs[0]+')'
 if k=='rise':return '(!'+xs[0]+' && '+xs[1]+')'
 if k in ('lt','le','eq'):return '(decide ('+xs[0]+{'lt':' < ','le':' ≤ ','eq':' = '}[k]+xs[1]+'))'
 if k=='if':return '(if '+xs[0]+' then '+xs[1]+' else '+xs[2]+')'
 raise ValueError(k)
def generate(rules):
 out=['import Lean']
 for r in rules:
  if r['outputType']!='bool' or any(t not in ('bool','day','month') for t in r['variables'].values()):continue
  args=' '.join(f"(v_{name(x)} : {'Bool' if t=='bool' else 'Nat'})" for x,t in r['variables'].items())
  out.append(f"def {name(r['id'])} {args} : Bool := {expr(r['expression'])}")
 out += [
 'theorem acquisition_matches_transition (a b c d e f : Bool) : pension_acquisition_I a b c d e f = (!(a && b && c) && d && e && f) := by cases a <;> cases b <;> cases c <;> cases d <;> cases e <;> cases f <;> decide',
 'theorem no_payment_during_stop (s e a b m : Nat) : pension_month_due s e a b m = true → ¬ (a < m ∧ m ≤ b) := by intro h hstop; simp [pension_month_due, hstop.1, hstop.2] at h',
 'theorem application_needs_requested (a he h se s e : Bool) : pension_application_permission a he h se s e false = false := by simp [pension_application_permission]']
 return '\n'.join(out)+'\n'
if __name__=='__main__':
 r=json.load(open(sys.argv[1]));Path(sys.argv[2]).write_text(generate(r['rules']))
