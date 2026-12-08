"""Classify parser disagreements by source overlap and target structure; no semantic verdict."""
import collections,gzip,hashlib,heapq,importlib.util,json,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('merge-citation-ledgers.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def prefix(a,b):return len(a)<len(b) and b[:len(a)]==a
def classify(t,cmp):
 if t in cmp:return 'exact-target'
 same=[p for law,p in cmp if law==t[0]]
 if not same:return 'different-target-law'
 if any(prefix(p,t[1]) or prefix(t[1],p) for p in same):return 'target-depth-difference'
 return 'different-path-same-law'
def run(local,external):
 by=collections.defaultdict(list);counts=collections.Counter();categories=collections.Counter();bases=collections.Counter();samples=collections.defaultdict(list)
 for a in m.rows(local):by[a['sourceId']].append(a)
 for a in m.rows(external):
  t=m.target(a['evidence']);hits=[r for r in by.get(a['sourceId'],[]) if a['offset']<r['end'] and r['offset']<a['end']]
  if not hits:continue
  cmp={k for r in hits for e in r['evidence'] if (k:=m.target(e)) is not None}
  if t is None or not cmp:counts['not-comparable']+=1;continue
  k=classify(t,cmp);counts[k]+=1
  if k=='exact-target':continue
  for r in hits:
   for e in r['evidence']:
    if m.target(e) is not None:bases[(k, a['evidence']['family'], e['family'],e.get('kind','none'), 'external-self' if t[0]==a['sourceLaw'] else 'external-other')]+=1
  same_span=any((r['offset'],r['end'])==(a['offset'],a['end']) for r in hits);categories[k+(' / same span' if same_span else ' / partial overlap')]+=1
  example=dict(sourceLaw=a['sourceLaw'],revision=a['sourceRevision'],xmlPath=a['sourceXmlPath'],sourceId=a['sourceId'],reference=a['reference'],offset=a['offset'],externalTarget=t,localTargets=sorted(cmp))
  score=int(hashlib.sha256(json.dumps(example,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),16)
  heap=samples[k];entry=(-score,json.dumps(example,ensure_ascii=False))
  if len(heap)<20:heapq.heappush(heap,entry)
  elif score<-heap[0][0]:heapq.heapreplace(heap,entry)
 return {'counts':counts,'breakdown':categories,'basisBreakdown':[{'kind':k[0],'externalFamily':k[1],'localFamily':k[2],'localKind':k[3],'externalSelf':k[4],'count':v} for k,v in sorted(bases.items())],'samples':{k:[json.loads(x[1]) for x in sorted(h,reverse=True)] for k,h in samples.items()},'note':'Structural comparison, not proof of which extraction is right. Prefix differences can reflect omitted subdivisions; partial overlaps can refer to different mentions.'}
if __name__=='__main__':
 r=run(sys.argv[1],sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['breakdown'])
