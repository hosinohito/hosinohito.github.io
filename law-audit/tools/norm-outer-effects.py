"""Separate outer declarative/legal-effect forms from inner definition markers.
A fallback label is not an interpreted rule; it identifies the final clause for reading.
"""
import collections,gzip,importlib.util,json,re,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-nested-clauses.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
RX=[(k,re.compile(v+'$')) for k,v in [
 ('transition-preserved',r'なお従前の例による'),
 ('reading-replacement',r'(?:と読み替える|と読替える)(?:ものとする)?'),
 ('application',r'(?:の規定を|を)(?:適用する|準用する)'),
 ('preserved-effect',r'(?:なお)?その効力を有する'),
 ('delegation',r'(?:政令|省令|規則|内閣府令|条例)で定める'),
 ('exception-reference',r'この限りでない'),
 ('release',r'(?:義務|責任)を免れる'),
 ('normative-declaration',r'(?:ものとする|とする)'),
 ('list-condition',r'(?:であること|すること|しないこと|でないこと)')]]
def parse(q):
 x=m.structure(q)
 if x is None:return None
 outer=''.join(q[a:b] for a,b in x[0]).strip().removesuffix('。')
 for k,rx in RX:
  if rx.search(outer):return k
def run(src):
 c=collections.Counter();types=collections.Counter();samples=[]
 for line in gzip.open(src,'rt'):
  r=json.loads(line);q=r['quote']
  if m.m.parse(q):continue
  c['prior-unresolved']+=1
  k=parse(q)
  if not k:continue
  types[k]+=1;c['fallback-classified']+=1
  if r['law']=='129AC0000000089' and len(samples)<8:samples.append({'law':r['law'],'revision':r['revision'],'path':r['path'],'quote':q,'outerCandidate':k})
 return {'counts':c,'fallbackTypes':types,'examples':samples,'note':'Fallback terminal forms for previously unresolved records; some are list fragments, not independent rules.'}
if __name__=='__main__':
 r=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['fallbackTypes'])
