"""Broaden terminal-marker coverage without claiming semantic parsing.
Lattice shape is shared, but modal labels are inferred only from final visible text.
"""
import collections,gzip,importlib.util,json,re,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('l',Path(__file__).with_name('norm-span-lattice.py'));l=importlib.util.module_from_spec(s);s.loader.exec_module(l)
REGEX=[
 ('effort',r'努め(?:なければならない|るものとする|ること)'),
 ('penalty',r'(?:刑|拘禁刑|懲役|禁錮|罰金|科料|過料)(?:に処する|に処せられる|を科する|に処す)'),
 ('definition',r'(?:をいう|を意味する)'),
 ('effect',r'(?:とみなす|と推定する|効力を生ずる|効力を失う|無効とする|無効である|を準用する)'),
 ('right',r'(?:権利を有する|請求権を有する|権利を取得する|請求する権利がある)'),
 ('exemption',r'(?:適用しない|適用されない|ことを要しない|しなくてもよい|する必要がない|義務を免ずる|責任を免れる)'),
 ('inability',r'(?:ことができない|ことを得ない)'),
 ('prohibition',r'(?:てはならない|てはならぬ)'),
 ('permission',r'(?:ことができる|ことを得る|てもよい|ことを妨げない)'),
 ('duty',r'(?:なければならない|べきものとする|するものとする|を要する)')]
RX=[(k,re.compile(v+'$')) for k,v in REGEX]
def parse(q):
 data=l.segment(q)
 if data is None:return None
 q,p=data
 if not p:return None
 tail=p[-1];hits=[]
 for k,rx in RX:
  m=rx.search(tail['text'])
  if m:hits.append((len(m[0]),k,m))
 if not hits:return None
 _,k,m=max(hits,key=lambda x:x[0])
 # A phrase that is wholly quoted or parenthesized cannot be final under this grammar.
 if m.start()==0 and len(p)==1:return None
 return {'type':k,'terminalStart':tail['start']+m.start(),'terminalEnd':tail['end'],'conditionAnchorCount':sum(bool(l.ANCHOR.search(x['text'])) for x in p[:-1]),'topicCandidates':[i for i,x in enumerate(p[:-1]) if l.TOPIC.search(x['text'])],
         'reviewRequired':True}
def run(src):
 c=collections.Counter();pairs=collections.Counter()
 for line in gzip.open(src,'rt'):
  row=json.loads(line);c['input']+=1
  r=parse(row['quote'])
  if r is None:c['unresolved']+=1;continue
  c['terminal-marker']+=1;pairs[(row['normType'],r['type'])]+=1
  if r['conditionAnchorCount']:c['explicit-condition-anchor']+=1
  if r['topicCandidates']:c['grammatical-topic-candidate']+=1
 return {'counts':c,'typePairs':[{'broad':a,'terminal':b,'count':n} for (a,b),n in sorted(pairs.items())],'note':'Terminal surface labels only; not proof of legal actor, condition, or effect.'}
if __name__=='__main__':
 r=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
