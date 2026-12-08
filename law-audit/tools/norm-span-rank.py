"""Rank candidate condition spans using transparent local boundary evidence.
Keep alternatives and do not turn a score into legal certainty.
"""
import collections,gzip,importlib.util,json,re,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-span-lattice.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
QUALIFIER=re.compile(r'(?:について|までに|によって|により|のために|に関し|に限って)$')
def rank(r):
 parts=r['segments'];ranked=[]
 for c in r['conditions']:
  end=c['endSegment'];options=[]
  for start in c['startSegments']:
   score=0;reasons=[]
   for i in range(start,end):
    t=parts[i]['text']
    if i in r['topicCandidates'] and t.endswith('は'):
     score-=5;reasons.append('includes-topic')
    elif i in r['topicCandidates'] and t.endswith('が'):
     score+=1;reasons.append('includes-possible-condition-subject')
    elif QUALIFIER.search(t):score+=2;reasons.append('includes-condition-qualifier')
    else:score-=1;reasons.append('unclassified-prefix')
   if c['connector']:
    if start==end:score-=6;reasons.append('connector-without-left-clause')
    else:
     score+=5;reasons.append('connector-includes-left-clause')
     if any(x['endSegment'] in range(start,end) for x in r['conditions']):score+=2;reasons.append('includes-prior-anchor')
   if start>0 and parts[start]['text'].startswith(('又は','若しくは','及び','並びに')):score-=4;reasons.append('starts-with-connector')
   options.append(dict(start=start,end=end,score=score,reasons=reasons))
  options.sort(key=lambda x:(-x['score'],x['start']))
  gap=options[0]['score']-options[1]['score'] if len(options)>1 else None
  ranked.append(dict(anchor=end,options=options,uniqueTop=gap is None or gap>0,scoreGap=gap))
 return ranked
def choose(r):
 # Use only top-ranked options; an earlier anchor covered by a later coordinated span is superseded.
 result=[]
 for c in rank(r):
  if not c['uniqueTop']:continue
  p=c['options'][0];a,b=p['start'],p['end']
  if r['conditions'][next(i for i,x in enumerate(r['conditions']) if x['endSegment']==b)]['connector']:
   result=[(x,y) for x,y in result if not (a<=x and y<b)]
  result.append((a,b))
 return result
def evaluate(source):
 c=collections.Counter()
 for line in gzip.open(source,'rt'):
  row=json.loads(line);r=row['lattice'];c['rules']+=1
  for a in rank(r):
   c['anchors']+=1
   if a['uniqueTop']:c['unique-score-top']+=1
   else:c['tied-top']+=1
   if a['scoreGap'] is not None:c['multiple-options']+=1
   if a['scoreGap'] is not None and a['scoreGap']>=3:c['margin-at-least-3']+=1
 return {'counts':c,'note':'Scores rank structural alternatives, not probability of legal correctness.'}
if __name__=='__main__':
 r=evaluate(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
