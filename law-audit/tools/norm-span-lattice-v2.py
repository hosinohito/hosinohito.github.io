"""Lossless top-level clause segmentation with explicit alternatives.
A condition anchor determines a right boundary, not a unique left boundary or actor.
All unassigned words remain in source spans; no semantic agent is inferred from a topic particle.
"""
import collections,gzip,importlib.util,json,re,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('n',Path(__file__).with_name('norm-v2.py'));n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
ANCHOR=re.compile(r'(?:場合|とき|際)(?:において(?:も|は)?|に限り|を除き|には|は|にも|に|であって)?$|(?:にあ[っつ]ては|に当[たつっ]ては|限り)$')
JOIN=re.compile(r'^(又は|若しくは|及び|並びに)')
TOPIC=re.compile(r'(?:は|が)$')
def segment(q):
 parts,ok=n.split_top(q.strip().removesuffix('。'))
 if not ok:return None
 # exact offsets including original commas, so spans can be reconstructed verbatim
 q=q.strip().removesuffix('。');start=0;segments=[]
 for part in parts:
  end=start+len(part);assert q[start:end]==part
  segments.append({'start':start,'end':end,'text':part})
  start=end+1
 return q,segments
def anchor_surface(text):
 # Top-level parentheticals may separate a condition noun from its suffix.
 stack=[];out=[]
 for ch in text:
  if ch in n.OPEN:stack.append(n.OPEN[ch]);continue
  if stack and ch==stack[-1]:stack.pop();continue
  if not stack:out.append(ch)
 return ''.join(out)
def lattice(q):
 data=segment(q)
 if data is None:return None
 q,parts=data
 if not parts:return None
 modal=None;end=parts[-1]
 for k,rx in n.RX:
  m=rx.search(end['text'])
  if m:modal={'type':k,'start':end['start']+m.start(),'end':end['end']};break
 if modal is None:return None
 anchors=[];topics=[];previous=-1
 for i,p in enumerate(parts[:-1]):
  text=p['text']
  if ANCHOR.search(anchor_surface(text)):
   lo=previous+1
   # A coordination marker may connect an entire earlier anchored condition.
   if JOIN.match(text) and previous>=0 and not anchor_surface(parts[previous]['text']).endswith(('場合において','場合においても','ときにおいて','ときにおいても')):lo=anchors[-1]['minStart']
   # Every boundary is retained until the immediately preceding independent anchor.
   # The nearest boundary is not asserted correct and topic candidates can be included.
   starts=list(range(lo,i+1));anchors.append({'endSegment':i,'minStart':lo,'startSegments':starts,'connector':JOIN.match(text)[1] if JOIN.match(text) else None})
   previous=i
  elif TOPIC.search(text):
   topics.append(i)
 return {'segments':parts,'conditions':anchors,'topicCandidates':topics,'modality':modal,'predicateTail':{'start':end['start'],'end':modal['start']},
         'unassigned_policy':'No segment is assigned to action or agent unless reviewed; alternative condition starts are independent options, not a Cartesian product.'}
def span(r,start,end):
 a,b=r['segments'][start],r['segments'][end]
 return a['start'],b['end']
def evaluate(src,dst):
 c=collections.Counter()
 with gzip.open(src,'rt') as f,gzip.open(dst,'wt') as out:
  for l in f:
   row=json.loads(l);r=lattice(row['quote']);c['input']+=1
   if r is None:c['unparsed']+=1;continue
   c['parsed']+=1
   c['conditionAnchors']+=len(r['conditions']);c['ambiguousConditionAnchors']+=sum(len(x['startSegments'])>1 for x in r['conditions'])
   c['candidateStarts']+=sum(len(x['startSegments']) for x in r['conditions'])
   c['topicCandidates']+=len(r['topicCandidates'])
   if r['conditions']:c['rulesWithConditionAnchor']+=1
   if any(x['connector'] for x in r['conditions']):c['rulesWithLinkedAnchor']+=1
   rec={k:row[k] for k in ('law','revision','scopeIndex','path','sentence')};rec['lattice']=r
   out.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n')
 return {'counts':c,'note':'Candidate boundaries, not resolved logical formulas.'}
if __name__=='__main__':
 r=evaluate(sys.argv[1],sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
