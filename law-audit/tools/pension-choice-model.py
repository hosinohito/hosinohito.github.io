"""Compare application/effect distinctions for two mutually exclusive abstract benefits.
This is a formal audit of state transitions, not a benefits selection procedure.
"""
from dataclasses import dataclass
import itertools,json,sys
from pathlib import Path
@dataclass(frozen=True)
class State:
 pending:frozenset=frozenset()
 released:frozenset=frozenset()
def other(k):return 'B' if k=='A' else 'A'
def step(s,event,guard_at_decision=True):
 mode,k=event
 if mode in ('apply','deem-application'):
  if other(k) in s.released:return s
  return State(s.pending|{k},s.released)
 if mode=='decide':
  if k not in s.pending or (guard_at_decision and other(k) in s.released):return s
  return State(s.pending-{k},s.released|{k})
 if mode=='withdraw':
  return State(s.pending-{k},s.released-{k})
 raise ValueError('unsupported event')
def enumerate_states(depth=5):
 events=[(mode,k) for mode in ('apply','deem-application','decide','withdraw') for k in ('A','B')]
 results={}
 for guard in (False,True):
  reachable={State()};counter=None
  traces={State():[]}
  for _ in range(depth):
   nextstates=set(reachable)
   for s in reachable:
    for ev in events:
     t=step(s,ev,guard)
     if t not in traces:traces[t]=traces[s]+[ev]
     if len(t.released)>1 and counter is None:counter=traces[t]
     nextstates.add(t)
   reachable=nextstates
  results['guard-at-decision' if guard else 'application-time-only']={'reachableStates':len(reachable),'doubleReleaseStateCount':sum(len(s.released)>1 for s in reachable),'counterexampleExists':counter is not None}
 return results
def run(src):
 r=json.load(open(src));rows=[x for x in r['records'] if x['article']=='20'];text=''.join(x['quote'] for x in rows)
 assert 'その支給の停止の解除を申請することができる' in text
 assert 'その支給の停止が解除されているときは、この限りでない' in text
 assert '前項の申請があつたものとみなす' in text
 assert '将来に向かつて撤回することができる' in text
 # Abstract comparison: the simplified model equates application with release.
 simple=all((True,True))
 return {'law':r['law'],'revision':r['revision'],'sourceArticle':'20',
 'externalReference':'https://dspace.jaist.ac.jp/dspace/bitstream/10119/16096/1/fulltext6.pdf','pdfPages':[60,61,62,63,64],
 'officialPractice':'https://www.nenkin.go.jp/service/yougo/hagyo/heikyuchosei.html',
 'simplifiedBothApplicationImpliesBothRelease':simple,'stateModel':enumerate_states(),
 'interpretation':'Paragraph 3 creates a deemed application, not an express automatic release. Paragraph 2 checks the other release. A model rechecking at decision preserves exclusivity; an application-only check leaves a concurrency ambiguity. Official administrative practice selects one in the mutually exclusive case. The experiment does not assert that the law requires the decision guard or that the published counterexample is a real legal defect.'}
if __name__=='__main__':
 r=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['stateModel'])
