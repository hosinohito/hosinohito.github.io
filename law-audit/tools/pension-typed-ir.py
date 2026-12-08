"""Translate reviewed source examples into the shared typed IR and cross-check prior models."""
import importlib.util,itertools,json,sys,zipfile,hashlib,re
from lxml import etree as E
from pathlib import Path
def load(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
ir=load('typed-rule-ir');p=load('pension-independent-model');a=load('pension-arithmetic-model')
V=ir.v;C=ir.c;O=ir.op
def source(base,article,para,children=False):
 path=[['Article',article],['Paragraph',para]]
 rows=[x for x in base['records'] if x['path'][:2]==path and (children or x['path']==path)]
 if not rows:raise ValueError('source missing')
 return [dict(law=base['law'],revision=base['revision'],path=x['path'],sentence=x['sentence'],textHash=x['sha256']) for x in rows]
def source17(z,base):
 k=base['law']+'_'+base['revision'];root=E.fromstring(z.read(k+'/'+k+'.xml'));xs=root.xpath('LawBody/MainProvision//Article[@Num="17"]/Paragraph[@Num="1"]/ParagraphSentence/Sentence')
 return [dict(law=base['law'],revision=base['revision'],path=[['Article','17'],['Paragraph','1']],sentence=x.get('Num'),textHash=hashlib.sha256(re.sub(r'\s+','',''.join(x.itertext())).encode()).hexdigest()) for x in xs]
def make(base,base2,z):
 rules=[]
 # Type I exclusive subdomain, no other pension category in either state.
 vars={x:'bool' for x in ('age0','home0','clear0','age1','home1','clear1')}
 curr=O('all',V('age1'),V('home1'),V('clear1'))
 expr=O('all',curr,O('any',*(O('rise',V(x+'0'),V(x+'1')) for x in ('age','home','clear'))))
 rules.append(ir.rule('pension-acquisition-I',source(base,'7','1',True)+source(base,'8','1',True),vars,expr,'state-effect','daily'))
 vars={x:'month' for x in ('start','end','stopStart','stopEnd','month')}
 span=lambda start,end:O('all',O('lt',V(start),V('month')),O('le',V('month'),V(end)))
 rules.append(ir.rule('pension-month-due',source(base,'18','1')+source(base,'18','2'),vars,O('all',span('start','end'),O('not',span('stopStart','stopEnd'))),'status','monthly'))
 vars={x:'bool' for x in ('applicant','headExists','headQual','spouseExists','spouseQual','excluded','application')}
 expr=O('all',V('application'),V('applicant'),O('any',O('not',V('headExists')),V('headQual')),O('any',O('not',V('spouseExists')),V('spouseQual')),O('not',V('excluded')))
 rules.append(ir.rule('pension-application-permission',source(base,'90','1',True),vars,expr,'permission','application'))
 vars={'base':'money','weightedRatio':'ratio'}
 rules.append(ir.rule('pension-rounded-amount',source(base2,'27','1')+source17(z,base2),vars,O('round',O('mul',O('round',V('base'),C('money',100)),V('weightedRatio')),C('money',1)),'amount','calculation'))
 return rules
def verify(rules):
 r=rules[0];c=0
 for vals in itertools.product((False,True),repeat=6):
  f=dict(zip(r['variables'],vals));expected=all(vals[3:]) and not all(vals[:3]);assert ir.evaluate(r['expression'],r['variables'],f)==expected;c+=1
 r=rules[1];months=0
 for start,end,ss,se in itertools.product(range(5),repeat=4):
  if start>end or ss>se:continue
  expected=p.pay_period(start,end,ss,se)
  for m in range(5):
   f=dict(start=start,end=end,stopStart=ss,stopEnd=se,month=m);assert ir.evaluate(r['expression'],r['variables'],f)==(m in expected);months+=1
 r=rules[2];app=0
 for vals in itertools.product((False,True),repeat=7):
  f=dict(zip(r['variables'],vals));expected=f['application'] and not(f['excluded'] or not f['applicant'] or (f['headExists'] and not f['headQual']) or (f['spouseExists'] and not f['spouseQual']))
  assert ir.evaluate(r['expression'],r['variables'],f)==expected;app+=1
 r=rules[3];amounts=0
 from fractions import Fraction
 for b in range(780850,780951,10):
  for m in range(120,481):
   f={'base':b,'weightedRatio':Fraction(m,480)}
   assert ir.evaluate(r['expression'],r['variables'],f)==a.source_amount(b,f['weightedRatio']);amounts+=1
 return dict(acquisition=c,monthly=months,application=app,amount=amounts)
if __name__=='__main__':
 b,b2=(json.load(open(x)) for x in sys.argv[1:3]);rules=make(b,b2,zipfile.ZipFile(sys.argv[4]));checks=verify(rules)
 Path(sys.argv[3]).write_text(json.dumps({'rules':rules,'checks':checks,'note':'Reviewed partial expressions in one typed format, not automatic semantic transformation.'},ensure_ascii=False,indent=2));print(checks)
