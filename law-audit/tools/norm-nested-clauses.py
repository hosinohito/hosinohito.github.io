"""Separate parenthetical definition/effect markers from the surrounding rule.
Offsets refer to original quote; do not flatten a definition into an outer obligation.
"""
import collections,gzip,importlib.util,json,re,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-terminal.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
OPEN={'（':'）','(':')','「':'」','『':'』','［':'］','【':'】','〔':'〕'}
DEFINITION=re.compile(r'(?:をいう|を意味する)(?=[。．、；]|$)')
EFFECT=re.compile(r'(?:とみなす|と推定する|を準用する)(?=[。．、；]|$)')
def structure(q):
 stack=[];spans=[];outer=[];quotes=[];last=0
 for i,c in enumerate(q):
  if c in OPEN:
   if not stack and c in ('（','('):outer.append((last,i))
   stack.append((c,i))
  elif stack and c==OPEN[stack[-1][0]]:
   op,start=stack.pop()
   quoted=any(a in ('「','『') for a,_ in stack) or op in ('「','『')
   if op in ('「','『'):quotes.append((start,i+1))
   if not quoted and op in ('（','('):spans.append((start+1,i))
   if not stack and op in ('（','('):last=i+1
 if stack:return None
 outer.append((last,len(q)))
 return outer,spans,quotes
def layers(q):
 st=structure(q)
 if st is None:return None
 outer,spans,quotes=st
 # Match a marker at its innermost unquoted parenthetical level exactly once.
 defs=[];effects=[]
 for a,b in sorted(spans,key=lambda t:t[1]-t[0]):
  for rx,out in ((DEFINITION,defs),(EFFECT,effects)):
   for x in rx.finditer(q,a,b):
    pos=(x.start(),x.end())
    if any(a<=pos[0]<b for a,b in quotes):continue
    if any(z['marker']==pos for z in out):continue
    out.append({'parenthetical':(a,b),'marker':pos})
 outer_text=''.join(q[a:b] for a,b in outer)
 # Keep top-level quoted objects/terms; strip only outer parenthetical spans.
 return {'definitions':defs,'effects':effects,'outerMarker':m.parse(outer_text),'outerSpans':outer}
def run(src):
 c=collections.Counter();pairs=collections.Counter();samples=[]
 for line in gzip.open(src,'rt'):
  r=json.loads(line);q=r['quote'];x=layers(q)
  c['input']+=1
  if x is None:c['unbalanced']+=1;continue
  if x['definitions']:c['with-nested-definition']+=1;c['definition-markers']+=len(x['definitions'])
  if x['effects']:c['with-nested-effect']+=1;c['effect-markers']+=len(x['effects'])
  if not m.parse(q):
   c['previous-unresolved']+=1
   if x['definitions']:c['unresolved-with-nested-definition']+=1
   if x['outerMarker']:c['unresolved-with-outer-marker']+=1
   if x['definitions'] and x['outerMarker']:c['unresolved-with-both']+=1
  if x['definitions'] and x['outerMarker']:
   pairs[(r['normType'],x['outerMarker']['type'])]+=1
   if r['law']=='129AC0000000089' and len(samples)<5:
    samples.append({'law':r['law'],'revision':r['revision'],'path':r['path'],'quote':q,'layers':x})
 return {'counts':c,'outerTypes':[{'previous':a,'outer':b,'count':n} for (a,b),n in sorted(pairs.items())],'examples':samples,'note':'Nested and surrounding labels are separate hypotheses; offsets retained, legal scope not inferred.'}
if __name__=='__main__':
 r=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
