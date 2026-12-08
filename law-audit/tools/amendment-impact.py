"""Trace amendment identity and screen unchanged explicit same-law references.
Candidate only: an unchanged literal may intentionally target the replacement.
"""
import importlib.util,re,json
from pathlib import Path
def load(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
u=load('amendment-unified');T=u.T
def trace(before,ops):
    state=before
    # Identity follows the same structural operations without comparing text.
    identities={k:[str(i)] for i,k in enumerate(before)}
    idx={str(i):k for i,k in enumerate(before)}
    for n,op in enumerate(ops):
        state=u.apply(state,[op])
        kind,p,*args=op
        if kind in ('delete','move','shift'):identities=u.r.apply(identities,[op])
        elif kind=='add':
            # determine the single added provision; it does not inherit identity
            added=state.keys()-identities.keys()
            if len(added)!=1:raise ValueError('ambiguous addition')
            identities[next(iter(added))]=['new:'+str(n)]
    if identities.keys()!=state.keys():raise ValueError('identity inventory mismatch')
    return state,{k:idx.get(v[0]) for k,v in identities.items()}
def check(before,ops):
    after,origin=trace(before,ops)
    reverse={v:k for k,v in origin.items() if v is not None}
    hits=[]
    # Only an explicit article path at sentence start, with no quotation or external-law prefix.
    for k,old in before.items():
        if k[0][0]!='MainProvision' or len(old)!=1:continue
        newkey=reverse.get(k)
        if newkey is None or after.get(newkey)!=old:continue
        m=re.match(r'^('+T+r')',old[0])
        if not m or m[1].startswith('同'):continue
        try:p=u.r.resolve(m[1],())
        except ValueError:continue
        if not p or p[0][0]!='Article':continue
        # Refuse a range or qualifier that this parser cannot resolve.
        if old[0][m.end():].startswith(('から','及び','又は','若しくは','まで','のうち')):continue
        target=(k[0],p)
        if target not in before or len(before[target])!=1:continue
        dst=reverse.get(target)
        if origin.get(target)==target:continue
        hits.append({'sourceBefore':k,'sourceAfter':newkey,'literal':m[1],
          'targetBefore':target,'oldTargetNow':dst,'kind':'absent' if target not in after else 'retargeted',
          'sourceText':old[0]})
    return hits
