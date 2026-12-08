"""Typed rule expression: arbitrary Boolean applicability and alternative actions.
Evaluation is over explicitly transcribed facts, not legal advice or automatic interpretation.
"""
import itertools,json,sys,zipfile,re
from pathlib import Path
from lxml import etree as E
def atom(k):return ['atom',k]
def AND(*xs):return ['all',*xs]
def OR(*xs):return ['any',*xs]
def NOT(x):return ['not',x]
def truth(expr,facts):
 kind,*args=expr
 if kind=='atom':
  v=facts[args[0]]
  if type(v) is not bool:raise ValueError('boolean required')
  return v
 if kind=='not':
  if len(args)!=1:raise ValueError('negation arity')
  return not truth(args[0],facts)
 if kind in ('all','any'):
  if not args:raise ValueError('empty expression')
  values=[truth(x,facts) for x in args];return all(values) if kind=='all' else any(values)
 raise ValueError('unknown expression')
def atoms(expr):
 if expr[0]=='atom':return {expr[1]}
 return set.union(set(),*(atoms(x) for x in expr[1:]))
def effect(rule,facts,actions):
 if not truth(rule['condition'],facts):return 'inactive'
 satisfied=truth(rule['action'],actions)
 return ('satisfied' if satisfied else 'violated') if rule['modality']=='duty' else ('violated' if satisfied else 'satisfied') if rule['modality']=='prohibition' else 'available'
def unknown(expr,facts):
 missing=sorted(atoms(expr)-facts.keys())
 if len(missing)>16:raise ValueError('too many facts')
 return sorted({truth(expr,facts|dict(zip(missing,x))) for x in itertools.product((False,True),repeat=len(missing))})
def case(lid,rev,a,p,mod,actor,cond,action,anchors):
 return dict(law=lid,revision=rev,article=a,paragraph=p,modality=mod,actor=actor,condition=cond,action=action,anchors=anchors)
# Explicit separate fact/action namespaces. Legal meaning limited to this provision.
def cases(rev):
 lid='417AC0000000086'
 return [
 case(lid,rev,'847','4','duty','company',AND(atom('no_action_within_60_days'),atom('request_from_eligible_person')),atom('notify_reasons'),['六十日以内','請求を受けたとき','通知しなければならない']),
 case(lid,rev,'627','5','duty','company',atom('creditor_timely_objection'),OR(atom('pay'),atom('provide_security'),atom('trust_assets')),['異議を述べたとき','弁済し','若しくは','又は','信託しなければならない']),
 case(lid,rev,'399_3','2','permission','selected_audit_member',atom('necessary_to_audit'),OR(atom('request_report'),atom('inspect_assets')),['必要があるとき','報告を求め','又は','調査をすることができる']),
 ]
def run(z,source):
 # Revision follows held-out source; ensure each anchor is in original XML.
 import gzip
 rev=next(x['revision'] for l in gzip.open(source,'rt') if (x:=json.loads(l))['law']=='417AC0000000086')
 result=cases(rev);k='417AC0000000086_'+rev;root=E.fromstring(z.read(k+'/'+k+'.xml'))
 for r in result:
  p=root.xpath('LawBody/MainProvision//Article[@Num=$a]/Paragraph[@Num=$p]',a=r['article'],p=r['paragraph'])
  if len(p)!=1:raise ValueError('source ambiguous')
  q=re.sub(r'\s+','',''.join(p[0].find('ParagraphSentence').itertext()))
  if any(a not in q for a in r['anchors']):raise ValueError('source anchor mismatch')
  r['sourceVerified']=True
 return {'rules':result,'note':'Hand-transcribed partial rules; additional governing law not modeled. Alternative actions are not independent cumulative duties.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(len(r['rules']))
