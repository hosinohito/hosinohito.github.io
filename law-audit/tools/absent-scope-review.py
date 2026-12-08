"""Classify literal absent-reference candidates against all numbered target scopes."""
import collections,gzip,json,re,sys
from pathlib import Path
p=Path(sys.argv[1]);data=json.load(open(p/'absent-explicit-review.json'));want=collections.defaultdict(set)
for r in data['candidates']:want[r['targetLaw']].add(tuple(r['targetPath']))
found=collections.defaultdict(set)
for l in gzip.open(p/'provisions.jsonl.gz','rt'):
 lid,rev,scope,path=json.loads(l)
 if lid in want and [x[0] for x in path] in (['Article'],['Article','Paragraph'],['Article','Paragraph','Item']):
  k=tuple(x[1] for x in path)
  if k in want[lid]:found[(lid,k)].add(scope)
c=collections.Counter();keys=collections.defaultdict(set);samples=collections.defaultdict(list)
for x in data['candidates']:
 q=x['quote'];ref=x['reference'];title=x['targetTitle'];pos=q.find(title+ref)
 # title with legal number intervening; inspect actual found suffix of title
 if pos<0:
  m=re.search(re.escape(title)+r'（[^）]*）'+re.escape(ref),q)
  pos=m.start() if m else -1
 before=q[:pos] if pos>=0 else ''
 k=tuple(x['targetPath']);scopes=found[(x['targetLaw'],k)]
 if scopes:status='target-exists-in-other-scope'
 elif before.endswith(('旧','施行日前','改正前','廃止前','従前','施行前')) or re.search(r'(?:改正前|廃止前|施行日前|旧法|従前の例|なお従前|従前の規定)',q):status='historical-context'
 elif '読み替' in q or '読替' in q:status='replacement-context'
 else:
  # Reject a partial reference matching a following word e.g. 第三条の一部.
  idx=q.find(ref,pos if pos>=0 else 0);tail=q[idx+len(ref):] if idx>=0 else ''
  if re.search(r'[のノ]一$',ref) and tail.startswith(('部','般','方','定','切','種','時','人','項')):status='numeral-inside-following-word'
  else:status='literal-target-absent-all-scopes'
 c[status]+=1;keys[status].add((x['sourceLaw'],x['sourceArticle'],x['targetLaw'],k))
 if len(samples[status])<15:samples[status].append({k:v for k,v in x.items() if k!='quote'})
 x['scopeReview']=status;x['matchingScopes']=sorted(scopes)
(p/'absent-scope-detail.json').write_text(json.dumps(data['candidates'],ensure_ascii=False,indent=2))
res={'counts':c,'distinctKeys':{k:len(v) for k,v in keys.items()},'examples':samples}
(p/'absent-scope-summary.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print(c,res['distinctKeys'])
