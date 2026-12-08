"""Coverage ledger for separate broad marker and narrow action extractors.
Exact source provenance and text matching; never infer semantic completeness from a count.
"""
import collections,gzip,json,sys,hashlib,re
from pathlib import Path
def key(r):
 return (r['law'],r['revision'],r['scopeIndex'],tuple(map(tuple,r['path'])),r.get('sentence',r.get('sentenceNum')),hashlib.sha256(r['quote'].encode()).digest())
def evaluate(broad,narrow):
 a=collections.defaultdict(collections.Counter);b=collections.defaultdict(collections.Counter)
 for line in gzip.open(broad,'rt'):
  r=json.loads(line);a[key(r)][r['normType']]+=1
 for line in gzip.open(narrow,'rt'):
  r=json.loads(line);b[key(r)][r['type']]+=1
 c=collections.Counter();table=collections.Counter();types=collections.Counter();remaining=collections.Counter()
 for k in a.keys()|b.keys():
  x,y=a.get(k,{}),b.get(k,{})
  c['broadOccurrences']+=sum(x.values());c['narrowOccurrences']+=sum(y.values())
  if len(x)!=1 or len(y)!=1 or sum(x.values())!=1 or sum(y.values())!=1:
   if not y:
    c['broadOnlyOccurrences']+=sum(x.values());remaining.update(x)
   elif not x:
    c['narrowOnlyOccurrences']+=sum(y.values())
   else:
    c['ambiguousSourceKeys']+=1
   continue
  old,new=next(iter(x)),next(iter(y));c['oneToOneMatched']+=1;table[(old,new)]+=1
 return {'counts':c,'broadOnlyByType':remaining,'matchedTypePairs':[{'broad':a,'narrow':b,'count':n} for (a,b),n in sorted(table.items())],
         'note':'Source sentence identity plus exact quote, not equivalence of legal meaning. Broad-only means absent from the narrower syntax recognizer.'}
if __name__=='__main__':
 r=evaluate(sys.argv[1],sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['broadOnlyByType'])
