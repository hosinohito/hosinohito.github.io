"""Candidate comparison restricted to civil/commercial law sample.
A grammatical topic and surface action are not assumed to denote the same legal subject/action.
"""
import collections,gzip,importlib.util,json,re,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('r',Path(__file__).with_name('norm-span-rank.py'));r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
SAFE={'129AC0000000089','417AC0000000086','408AC0000000109','423AC0000000051','423AC0000000052','425AC0000000048','322AC0000000132','354AC0000000004','401AC0000000091'}
CONTRADICT=[{'duty','prohibition'},{'permission','inability'},{'permission','prohibition'},{'duty','exemption'}]
def candidate(row):
 l=row['lattice'];parts=l['segments'];spans=r.choose(l)
 consumed={i for a,b in spans for i in range(a,b+1)}
 topics=[i for i in l['topicCandidates'] if i not in consumed and parts[i]['text'].endswith('は')]
 if len(topics)!=1:return None
 topic=parts[topics[0]]['text'][:-1];consumed.add(topics[0])
 tail=parts[-1];stem=tail['text'][:l['modality']['start']-tail['start']]
 if not stem:return None
 action='、'.join([p['text'] for i,p in enumerate(parts[:-1]) if i not in consumed]+[stem+'する'])
 return dict(topic=topic,action=action,type=l['modality']['type'],conditions=['、'.join(parts[i]['text'] for i in range(a,b+1)) for a,b in spans])
def run(src,law_filter=SAFE):
 g=collections.defaultdict(list);c=collections.Counter()
 for line in gzip.open(src,'rt'):
  x=json.loads(line)
  if law_filter is not None and x['law'] not in law_filter:continue
  a=candidate(x);c['input']+=1
  if a is None:continue
  c['with-topic-and-action']+=1
  a.update({k:x[k] for k in ('law','revision','scopeIndex','path','sentence')});g[(x['law'],x['scopeIndex'],a['topic'],a['action'])].append(a)
 groups=[]
 for k,rs in g.items():
  types={r['type'] for r in rs}
  if any(t<=types for t in CONTRADICT):
   groups.append({'law':k[0],'scopeIndex':k[1],'topic':k[2],'action':k[3],'rules':rs})
 return {'counts':c,'candidateGroups':groups,'note':'Civil/commercial sample only. Surface matches require independent source interpretation.' if law_filter is not None else 'All extracted lattice rows. Surface matching is candidate-only; legal subjects/actions/conditions require review.'}
if __name__=='__main__':
 result=run(sys.argv[1],None if '--all' in sys.argv[3:] else SAFE);Path(sys.argv[2]).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result['counts'],len(result['candidateGroups']))
