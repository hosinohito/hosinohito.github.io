"""Finite execution-order audit of explicitly transcribed amendment operations.
A stable law ID and location are distinct from a title or an old textual anchor.
An adjustment may replace the required title/anchor only on an explicitly earlier event.
Same-day order is reported as unresolved unless the caller supplies legal precedence.
"""
from dataclasses import dataclass
from itertools import permutations
@dataclass(frozen=True)
class Op:
    law: str
    field: str
    old: str
    new: str
    expected_title: str|None=None
@dataclass(frozen=True)
class Adjustment:
    prior_event: str
    op_index: int
    field: str
    old: str
    new: str
def execute(initial, events, order, adjustments=(), dates=None):
    if len(order)!=len(events) or set(order)!=set(events):raise ValueError('order must contain each event exactly once')
    state={k:dict(v) for k,v in initial.items()};seen=set()
    for name in order:
        staged={k:dict(v) for k,v in state.items()}
        for i,op in enumerate(events[name]):
            args=dict(vars(op))
            for adj in adjustments:
                event,a=adj
                if event!=name or a.op_index!=i or a.prior_event not in seen:continue
                # strict earlier day, not arbitrary order of equal-date operations.
                if dates is not None and dates[a.prior_event]>=dates[name]:continue
                if a.field not in ('expected_title','old','new'):raise ValueError('invalid adjustment field')
                if args[a.field]!=a.old:raise ValueError('adjustment anchor mismatch')
                args[a.field]=a.new
            row=staged.get(args['law'])
            if row is None:return {'status':'missing-law','event':name,'op':i}
            if args['expected_title'] is not None and row.get('title')!=args['expected_title']:
                return {'status':'title-mismatch','event':name,'op':i,'actual':row.get('title'),'expected':args['expected_title']}
            val=row.get(args['field'])
            if val is None or val.count(args['old'])!=1:return {'status':'anchor-mismatch','event':name,'op':i}
            row[args['field']]=val.replace(args['old'],args['new'],1)
        state=staged;seen.add(name)
    return {'status':'pass','state':state}
def audit(initial,events,adjustments=(),dates=None,precedence=()):
    if len(events)>7:raise ValueError('bounded enumeration: at most 7 events')
    if dates is not None and set(dates)!=set(events):raise ValueError('missing date')
    results=[]
    for order in permutations(events):
        pos={e:i for i,e in enumerate(order)}
        if any(pos[a]>=pos[b] for a,b in precedence):continue
        if dates is not None and any(dates[a]>dates[b] for a,b in zip(order,order[1:])):continue
        results.append({'order':order,**execute(initial,events,order,adjustments,dates)})
    if not results:raise ValueError('no admissible order')
    status='all-pass' if all(r['status']=='pass' for r in results) else 'all-fail' if all(r['status']!='pass' for r in results) else 'order-dependent'
    states={repr(sorted((k,sorted(v.items())) for k,v in r['state'].items())) for r in results if r['status']=='pass'}
    return {'status':status,'distinctSuccessfulStates':len(states),'sameDayOrderUnspecified':dates is not None and len(set(dates.values()))<len(dates) and len(results)>1,'results':results}
