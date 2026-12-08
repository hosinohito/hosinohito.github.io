"""Independent finite model for selected pension provisions.
Literally scoped source clauses, not advice or a full entitlement calculator.
"""
import itertools,json,sys
from pathlib import Path
def insured1(s):return s['ageBand']==1 and s['domicile'] and s['noExclusion']
def rises(old,new,key):return not old[key] and new[key]
def events(old,new):
 return (old['ageBand']==0 and new['ageBand']==1,rises(old,new,'domicile'),rises(old,new,'noExclusion'))
def compare_acquisition():
 states=[dict(ageBand=a,domicile=d,noExclusion=e) for a,d,e in itertools.product(range(3),(False,True),(False,True))]
 counts={'worlds':0,'unguarded_mismatches':0,'guarded_mismatches':0,'guarded_false_positive':0};examples=[]
 for a,b in itertools.product(states,repeat=2):
  if b['ageBand']-a['ageBand'] not in (0,1):continue
  counts['worlds']+=1;actual=insured1(b) and not insured1(a);raw=any(events(a,b));guard=insured1(b) and raw
  if raw!=actual:counts['unguarded_mismatches']+=1
  if guard!=actual:counts['guarded_mismatches']+=1
  if guard and not actual:counts['guarded_false_positive']+=1
  if raw!=actual and len(examples)<2:examples.append({'before':a,'after':b,'unguardedEvent':raw,'eligibleTransition':actual,'guardedEvent':guard})
 return {'counts':counts,'examples':examples,'scope':'Neither category 2 nor 3 on either day; age bands monotone, exclusions combined. Guard comes from Article 8 introductory reference to Article 7. No claim about other categories.'}
def months_active(start,end):return set(range(start+1,end+1)) if end>=start else set()
def pay_period(start,end,stop_start,stop_end):
 return months_active(start,end)-months_active(stop_start,stop_end)
def expected_period(start,end,stop_start,stop_end):
 return {m for m in range(12) if start<m<=end and not(stop_start<m<=stop_end)}
def compare_months():
 c={'worlds':0,'mismatches':0,'same_month_stop_cases':0}
 for start,end,a,b in itertools.product(range(12),repeat=4):
  if start>end or a>b:continue
  c['worlds']+=1
  if pay_period(start,end,a,b)!=expected_period(start,end,a,b):c['mismatches']+=1
  if a==b:
   c['same_month_stop_cases']+=1
   assert pay_period(start,end,a,b)==months_active(start,end)
 return c
def compare_backpayment_boundaries():
 # Synthetic months relative to an approval month. We compare permission prerequisites only,
 # not priority of partial repayments or amounts.
 cases=[]
 for gap in (-1,0,1,119,120,121):
  for eligible,approved,partial,remainder in itertools.product((False,True),repeat=4):
   source=eligible and approved and 1<=gap<=120 and (not partial or remainder)
   simplified=gap<=120
   cases.append((source,simplified,gap,eligible,approved,partial,remainder))
 return {'worlds':len(cases),'unqualified_simplification_mismatches':sum(a!=b for a,b,*_ in cases),
 'restricted_month_domain_and_prerequisites_mismatches':sum(a!=b for a,b,g,e,ap,p,r in cases if g>0 and e and ap and (not p or r)),
 'note':'One otherwise eligible exempt month assumed. Source has status, approval, earlier-month range and partial remainder prerequisites; book model focuses on exemption and order. No complete repayment procedure modeled.'}
def compare_application_effect():
 # Abstract qualifying status for each person, no financial thresholds encoded.
 c={'worlds':0,'eligibility_formula_mismatches':0,'decision_without_qualification':0,'eligible_not_decided':0}
 for applicant,headexists,headqual,spouseexists,spousequal,excluded,application,decision in itertools.product((False,True),repeat=8):
  # Independent direct reading: fail if any relevant person fails, or month excluded.
  blocked=excluded or not applicant or (headexists and not headqual) or (spouseexists and not spousequal)
  permission=application and not blocked
  # Equivalent implication form used in the external reference (abstracted).
  ref=not excluded and applicant and (not headexists or headqual) and (not spouseexists or spousequal)
  c['worlds']+=1
  if (not blocked)!=ref:c['eligibility_formula_mismatches']+=1
  if decision and not permission:c['decision_without_qualification']+=1;continue
  if permission and not decision:c['eligible_not_decided']+=1
  # Decision is a separate event, not the formula's truth value.
  ledger=permission and decision
  deemedApplicationDay=ledger
  assert not ledger or application
  assert deemedApplicationDay==ledger
 return c
def run(baseline):
 r=json.load(open(baseline))
 def clause(a,p):
  return [x['quote'] for x in r['records'] if x['path']==[['Article',a],['Paragraph',p]]]
 assert '前条の規定による被保険者は' in clause('8','1')[0]
 assert '第一号から第三号までのいずれか' in clause('8','1')[0]
 assert '同じ月に属する場合は、支給を停止しない' in ''.join(clause('18','2'))
 assert '支払期月でない月であつても' in ''.join(clause('18','3'))
 assert '申請のあつた日にされたものとみなす' in ''.join(clause('90','2'))
 assert '承認の日の属する月前十年以内' in ''.join(clause('94','1')) and 'その残余の額につき納付' in ''.join(clause('94','1'))
 return {'sourceRevision':r['revision'],'externalReference':'https://dspace.jaist.ac.jp/dspace/bitstream/10119/16096/1/fulltext6.pdf','benchmarkPages':[43,45,46,55,56,77,78,79,91,92],
 'article8':compare_acquisition(),'article18':compare_months(),'article94':compare_backpayment_boundaries(),'article90':compare_application_effect(),'comparison':'The publication reports a discrepancy for its event-only acquisition model. Adding the introductory eligibility scope eliminates it in the restricted category-1 domain. Article 18 monthly entitlement and suspension agree; irregular payment timing is outside a regular-even-month model. Model comparison, not legal determination.'}
if __name__=='__main__':
 r=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['article8']['counts'],r['article18'])
