"""Find undeclared one-kanji final-character variants of explicitly defined terms.
A lexical review candidate, not a finding of invalid law. No term-specific rules.
"""
import collections,re,json,sys
from pathlib import Path
from trace import nodes,flatten
KANJI=r'[一-龯々]'
DEF=re.compile(r'(?:以下(?:[^「」]{0,80})?|この(?:法律|条|項|節|章)において)「('+KANJI+r'{4,20})」(?:と(?:いう|称する)|という。)')
def all_sentences(j):
 for main in nodes(j['law_full_text'],'MainProvision'):
  for ar in nodes(main,'Article'):
   for s in nodes(ar,'Sentence'):
    yield ar.get('attr',{}).get('Num'),flatten(s)
def review(rows):
 rows=list(rows);defs=collections.defaultdict(set)
 for a,q in rows:
  for m in DEF.finditer(q):defs[m[1]].add(a)
 prefixes=collections.defaultdict(list)
 for t in defs:
  if not t.endswith('等'):prefixes[t[:-1]].append(t)
 if not prefixes:return {'definitions':len(defs),'candidates':[]}
 rx=re.compile(r'('+'|'.join(map(re.escape,sorted(prefixes,key=len,reverse=True)))+')('+KANJI+r')')
 found=collections.defaultdict(list)
 for a,q in rows:
  for m in rx.finditer(q):
   variant=m[1]+m[2]
   rest=q[m.end():]
   # Avoid consuming the start of a conjunction or a longer compound.
   if m[2] in '及又若並以' or (rest and rest[0] not in 'をがのにはとでへも、。）」）・又及若並'):continue
   if variant in defs:continue
   for term in prefixes[m[1]]:
    if variant!=term:found[(term,variant)].append([a,q])
 out=[]
 for (term,variant),hits in found.items():
  if len(hits)>3:continue  # high-frequency alternatives likely independent terminology; separate category in future.
  out.append({'defined':term,'variant':variant,'definitionArticles':sorted(defs[term]),'occurrences':len(hits),'quotes':hits})
 return {'definitions':len(defs),'candidates':out}
if __name__=='__main__':
 j=json.load(open(sys.argv[1]));r=review(all_sentences(j));r['revision']=j['revision_info']['law_revision_id'];Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['definitions'],len(r['candidates']))
