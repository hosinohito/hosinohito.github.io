"""Apply explicitly encoded amendments to a provision snapshot and screen structural consequences.
No natural-language inference: manual encoding of bill operations is required.
Input JSON: {"provisions":[{"law":"ID","path":["article","paragraph",...],"text":"...","refs":[{"law":"ID","path":[...]}]}],"operations":[...]}.
"""
import json,sys,collections,copy
from pathlib import Path
def key(r):return (r['law'],tuple(r['path']))
def validate(data):
 p=collections.defaultdict(list)
 for r in data:p[key(r)].append(r)
 errs=[]
 for k,v in p.items():
  if len(v)>1:errs.append({'kind':'duplicate','at':k,'count':len(v)})
 for k,r in p.items():
  if len(k[1])>1 and (k[0],k[1][:-1]) not in p:errs.append({'kind':'orphan','at':k})
  for rr in r:
   for ref in rr.get('refs',[]):
    t=key(ref)
    if ref.get('namedLaw') and ref['namedLaw']!=t[0]:errs.append({'kind':'citation-name-number-mismatch','at':k,'target':t,'namedLaw':ref['namedLaw']})
    if t not in p:errs.append({'kind':'dangling','at':k,'target':t})
 return errs
def lint(model):
 before=copy.deepcopy(model['provisions']);
 for n,r in enumerate(before):r['_origin']=n
 current=copy.deepcopy(before);issues=[];changed=[];approved_refs=set()
 for i,op in enumerate(model['operations'],1):
  k=key(op);at=[r for r in current if key(r)==k];kind=op['op']
  def fail(reason):issues.append({'kind':reason,'operation':i,'at':k})
  if kind=='add':
   if at:fail('add-target-already-exists');continue
   r=copy.deepcopy(op['value']);r['law']=k[0];r['path']=list(k[1]);r['_origin']='added-'+str(i);current.append(r)
  elif len(at)!=1:fail('target-not-unique');continue
  elif kind=='replace':
   old=op['old'];new=op['new'];s=at[0]['text']
   if not old or s.count(old)!=1:fail('replace-text-not-unique');continue
   at[0]['text']=s.replace(old,new,1)
   # New reference annotations must be encoded, not silently reused if explicitly changed.
   if 'refs' in op:at[0]['refs']=copy.deepcopy(op['refs']);approved_refs.add(at[0]['_origin'])
  elif kind=='delete':
   current=[r for r in current if not (r['law']==k[0] and tuple(r['path'][:len(k[1])])==k[1])]
  elif kind=='renumber':
   dest=tuple(op['to'])
   if not dest or dest==k[1] or dest[:len(k[1])]==k[1]:fail('invalid-renumber');continue
   affected=[r for r in current if r['law']==k[0] and tuple(r['path'][:len(k[1])])==k[1]]
   proposed=[(r['law'],dest+tuple(r['path'][len(k[1]):])) for r in affected]
   other={key(r) for r in current if r not in affected}
   if any(x in other for x in proposed):fail('renumber-destination-exists');continue
   for r,newkey in zip(affected,proposed):r['path']=list(newkey[1])
   # Do not change existing reference targets implicitly.
  else:fail('unknown-operation');continue
  changed.append(i)
 prior=validate(before);after=validate(current)
 old_at={key(r):r for r in before}; now_at={key(r):r for r in current}; old_id={r['_origin']:r for r in before}
 for r in current:
  prior_row=old_id.get(r['_origin'])
  if not prior_row or r['_origin'] in approved_refs:continue
  for ref in r.get('refs',[]):
   target=key(ref)
   if target in old_at and target in now_at and old_at[target]['_origin']!=now_at[target]['_origin']:after.append({'kind':'retargeted','at':key(r),'target':target})
 # only new structural failures; retained errors are tracked separately
 identity=lambda r:json.dumps(r,sort_keys=True)
 old={identity(r) for r in prior};new=[r for r in after if identity(r) not in old]
 return {'applied':changed,'operationIssues':issues,'newStructuralIssues':new,'preexistingIssues':prior,'afterCount':len(current)}
if __name__=='__main__':
 p=Path(sys.argv[1]);result=lint(json.loads(p.read_text()))
 print(json.dumps(result,ensure_ascii=False,indent=2))
 sys.exit(bool(result['operationIssues'] or result['newStructuralIssues']))
