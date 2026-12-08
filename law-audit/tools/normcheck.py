"""Mechanical, scope-sensitive candidate screening. Candidates require reading."""
import gzip,json,re,sys,collections
from pathlib import Path
p=Path(sys.argv[1]);groups=collections.defaultdict(lambda:collections.defaultdict(list))
def key(r):
 if r['normType'] not in ('duty','prohibition','permission','power_candidate'):return None
 s=r['quote'].strip()
 # Only exact action verb before a modal ending. No morphological guessing.
 endings={'duty':r'しなければならない[。．]?$', 'prohibition':r'してはならない[。．]?$', 'permission':r'することができる[。．]?$', 'power_candidate':r'することができる[。．]?$'}
 m=re.search(endings[r['normType']],s)
 if not m or r['exceptionQuote'] or re.search(r'場合|とき|限り|除く|除き|ただし|を除いて|にかかわらず|の規定',s):return None
 q=s[:m.start()]
 if not q or len(q)<8:return None
 return (r['law'],r['scopeIndex'],q)
with gzip.open(p/'norms.jsonl.gz','rt') as f:
 for l in f:
  r=json.loads(l);k=key(r)
  if k:groups[k][r['normType']].append(r)
out=[]
for k,v in groups.items():
 if 'prohibition' not in v:continue
 for kind in ('duty','permission','power_candidate'):
  for a in v.get(kind,[]):
   for b in v['prohibition']:out.append([a,b])
(p/'norm-candidates.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
print('exact same action opposed modal candidates',len(out))
