"""Compare regenerated mechanical outputs with historical reviewed/public outputs."""
import json,sys
from pathlib import Path
old,p,pub,report=map(Path,sys.argv[1:])
r=json.load(open(report));details=[]
a=json.load(open(old/'date-ranges.json'));b=json.load(open(p/'date-ranges.json'));assert {k:v for k,v in a.items() if k!='leanProof'}==b
details.append({'file':'date-ranges.json','status':'machine-core-equal','difference':'Existing file adds leanProof result; all computation fields exact.'})
a=json.load(open(old/'redundant-alias.json'));b=json.load(open(p/'redundant-alias.json'));assert {k:v for k,v in a.items() if k!='candidates'}=={k:v for k,v in b.items() if k!='candidates'};assert len(a['candidates'])==len(b['candidates']);assert all(all(x[k]==y[k] for k in x.keys()&y.keys()) and x.keys()-y.keys()=={'review'} and y.keys()-x.keys()=={'quote'} for x,y in zip(a['candidates'],b['candidates']))
details.append({'file':'redundant-alias.json','status':'machine-core-equal','difference':'Existing candidate adds manual review; regeneration adds full source quote; all shared extracted fields exact.'})
a=json.load(open(old/'conflicting-figures.json'));b=json.load(open(p/'conflicting-figures.json'));key=lambda x:(x['law'],x['revision'],x['signature']);A={key(x):x for x in a['groups']};B={key(x):x for x in b['groups']};assert not B.keys()-A.keys();assert all(len(A[k]['rows'])==len(B[k]['rows']) and all(all(x[n]==y[n] for n in x.keys()&y.keys()) for x,y in zip(A[k]['rows'],B[k]['rows'])) for k in B);assert all(A[k]['review']['classification']=='unit-parse-error' for k in A.keys()-B.keys())
details.append({'file':'conflicting-figures.json','status':'expected-version-difference','initialEligible':a['counts']['eligible'],'currentEligible':b['counts']['eligible'],'initialGroups':len(A),'currentGroups':len(B),'removedReviewedFalsePositiveGroups':len(A.keys()-B.keys()),'newGroups':0,'retainedPathsAndQuantitiesEqual':True,'difference':'Current matcher rejects fraction and fiscal-year false matches, as already described in the dashboard. Earlier published group list is historical; retained machine rows match.'})
extra=[]
for f in ['application-cycles.json','quantity-equivalence.json','table-totals.json','enumerated-counts.json']:
 a=json.load(open(pub/f));b=json.load(open(p/f));keys={'application-cycles.json':'cycles','table-totals.json':'examples'};k=keys.get(f)
 if k:
  assert all(a[n]==b[n] for n in (a.keys()&b.keys())-{k})
  assert len(a[k])==len(b[k]) and all(all(x[n]==y[n] for n in x.keys()&y.keys()) for x,y in zip(a[k],b[k]))
 else:assert all(a[n]==b[n] for n in a.keys()&b.keys())
 extra.append({'file':f,'status':'equal' if a==b else 'machine-core-equal','publishedOnlyFields':sorted(a.keys()-b.keys()),'regeneratedOnlyFields':sorted(b.keys()-a.keys()),'rowCount':len(a[k]) if k else None})
r.update(explainedDifferences=details,additionalPublishedComparisons=extra,note='All differences are documented rather than counted as whole-file equality. Manual/source review is a separate input, not synthesized by regeneration.')
json.dump(r,open(report,'w'),indent=2)
print('all explicit assertions passed',len(details),len(extra))
