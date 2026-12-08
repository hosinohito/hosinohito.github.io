"""Retain linked condition clauses as a single span; explicitly mark uncertainty.
Reparse original source quotes independently of v2 field boundaries. Not a general grammar.
"""
import collections,gzip,importlib.util,json,re,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('n',Path(__file__).with_name('norm-v2.py'));n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
JOIN=re.compile(r'^(又は|若しくは|及び|並びに)')
CONT=re.compile(r'(?:し|ず|れ|り|き|く|て|受け|認め|求め|定め|であり|でなく|せず|せしめ|ならず)$')
def merge(q):
 parts,balanced=n.split_top(q.strip().removesuffix('。'))
 if not balanced:return None
 out=[];flags=[]
 for x in parts[:-1]:
  if JOIN.match(x) and n.COND.search(x):
   if out and (n.COND.search(out[-1]) or CONT.search(out[-1])):
    prev=out.pop();items=[prev,x]
    # Include an earlier chain only when the immediately following clause begins with a connector.
    while out and JOIN.match(items[0]) and (n.COND.search(out[-1]) or CONT.search(out[-1])):
     items.insert(0,out.pop())
    if out and out[-1].endswith('が') and not n.COND.search(out[-1]):
     items.insert(0,out.pop());flags.append('condition-subject-candidate')
    if out and out[-1].endswith('によって'):
     items.insert(0,out.pop());flags.append('common-cause-candidate')
    out.append('、'.join(items));flags.append('linked-condition')
   else:
    flags.append('unresolved-condition-start');out.append(x)
  else:out.append(x)
 out.append(parts[-1])
 if not flags:return None
 # Reassemble without splitting any recovered condition span again.
 old=n.parse(q)
 if not old:return None
 conditions=[];actor=None;others=[]
 for x in out[:-1]:
  if n.COND.search(x):conditions.append(x);continue
  if actor is None and x.endswith(('は','が')) and not x.endswith(('には','では','については','としては','にあつては')):
   actor=x[:-1]
   if x.endswith('が') and any('、' in t for t in out[1:]):flags.append('possible-condition-subject')
   continue
  others.append(x)
 tail=out[-1];stem=None
 for k,rx in n.RX:
  m=rx.search(tail)
  if m:stem=tail[:m.start()];break
 if stem is None:return None
 action='、'.join(others+[stem+'する'])
 return {'type':old['type'],'conditions':conditions,'actor':actor,'action':action,'flags':sorted(set(flags)),
         'reviewRequired':True,'otherModal':bool(re.search(r'しなければならず|してはならず|しなければならない|してはならない|することができる|することができ、',action))}
def run(src,dst):
 c=collections.Counter();samples=[]
 with gzip.open(src,'rt') as f,gzip.open(dst,'wt') as out:
  for line in f:
   old=json.loads(line);c['rules']+=1;r=merge(old['quote'])
   if not r:continue
   c['linkedOrUnresolved']+=1
   for flag in r['flags']:c[flag]+=1
   if r['action']!=old['action']:c['changedAction']+=1
   if r['conditions']!=old['conditions']:c['changedCondition']+=1
   row={k:old[k] for k in ('law','revision','title','scope','scopeIndex','path','sentence','quote')}
   row.update(previous={k:old[k] for k in ('type','actor','action','conditions')},reparsed=r)
   out.write(json.dumps(row,ensure_ascii=False)+'\n')
   if len(samples)<12 and old['title']=='民法':samples.append(row)
 return {'counts':c,'examples':samples}
if __name__=='__main__':
 r=run(sys.argv[1],sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
