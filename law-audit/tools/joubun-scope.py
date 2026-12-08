"""Classify extracted target keys across main and supplementary scopes.
An unscoped key may identify many supplementary versions; this is not a resolved reference.
"""
import gzip,json,collections,sys
from pathlib import Path
p=Path(sys.argv[1])
scopes=collections.defaultdict(lambda:collections.defaultdict(set))
for l in gzip.open(p/'provisions.jsonl.gz','rt'):
 lid,rev,scope,path=json.loads(l)
 if not scope.startswith(('MainProvision:','SupplProvision:')):continue
 if tuple(x[0] for x in path) not in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]:continue
 scopes[lid][tuple(x[1] for x in path)].add(scope)
c=collections.Counter();examples=collections.defaultdict(list);unique=collections.defaultdict(set)
for l in gzip.open(p/'joubun-verified-refs.jsonl.gz','rt'):
 src,site,dst,k,status,q,t=json.loads(l)
 ss=scopes[dst].get(tuple(k),set());main=any(s.startswith('MainProvision:') for s in ss);sup=sum(s.startswith('SupplProvision:') for s in ss)
 if '附則' in q:kind='explicit-supplementary';status='scope-match' if sup==1 else 'multiple-supplementary' if sup else 'no-supplementary-key'
 else:kind='unscoped';status='main-only' if main and not sup else 'main-and-supplementary' if main and sup else 'supplementary-only' if sup else 'no-key'
 label=kind+'_'+status;c[label]+=1;unique[dst].add((tuple(k),main,sup))
 if len(examples[label])<5:examples[label].append([src,site,dst,k,q,sorted(ss)[:10]])
res={'counts':c,'uniqueKeys':sum(map(len,unique.values())),'examples':examples};(p/'joubun-scope.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print(c)
