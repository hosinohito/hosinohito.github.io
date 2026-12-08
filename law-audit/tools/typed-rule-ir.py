"""A typed intermediate representation for reviewed legal expressions.
Candidate extraction is separate. Variables are explicitly typed, and rules have provenance.
"""
from fractions import Fraction
import json
TYPES={'bool','int','day','month','money','ratio'}
def v(name):return ['var',name]
def c(t,value):return ['const',t,value]
def op(k,*args):return [k,*args]
def type_of(e,schema):
 if not isinstance(e,list) or not e:raise ValueError('invalid expression')
 k,*a=e
 if k=='var':
  if len(a)!=1 or a[0] not in schema:raise ValueError('unknown variable')
  return schema[a[0]]
 if k=='const':
  if len(a)!=2 or a[0] not in TYPES:raise ValueError('constant type')
  coerce(a[0],a[1]);return a[0]
 t=[type_of(x,schema) for x in a]
 if k in ('all','any') and t and all(x=='bool' for x in t):return 'bool'
 if k=='not' and t==['bool']:return 'bool'
 if k=='rise' and t==['bool','bool']:return 'bool'
 if k in ('eq','lt','le') and len(t)==2 and t[0]==t[1] and (k=='eq' or t[0]!='bool'):return 'bool'
 if k=='if' and len(t)==3 and t[0]=='bool' and t[1]==t[2]:return t[1]
 if k=='offset' and len(t)==2 and t[0] in ('day','month') and t[1]=='int':return t[0]
 if k in ('add','sub','min','max') and len(t)==2 and t[0]==t[1] and t[0] in ('int','money','ratio'):return t[0]
 if k=='mul' and t==['money','ratio']:return 'money'
 if k=='round' and t==['money','money']:return 'money'
 if k=='ratio' and t==['int','int']:return 'ratio'
 raise ValueError('invalid operator or units: '+str((k,t)))
def coerce(t,x):
 if t=='bool':
  if type(x) is not bool:raise ValueError('boolean expected')
  return x
 if t in ('day','month','int'):
  if type(x) is not int:raise ValueError('integer expected')
  return x
 if t in ('money','ratio'):
  if type(x) is bool:raise ValueError('numeric expected')
  return Fraction(x)
 raise ValueError('unknown type')
def evaluate(e,schema,values):
 type_of(e,schema)
 def ev(e):
  k,*a=e
  if k=='var':return coerce(schema[a[0]],values[a[0]])
  if k=='const':return coerce(*a)
  if k=='if':return ev(a[1]) if ev(a[0]) else ev(a[2])
  x=[ev(y) for y in a]
  if k=='all':return all(x)
  if k=='any':return any(x)
  if k=='not':return not x[0]
  if k=='rise':return not x[0] and x[1]
  if k=='eq':return x[0]==x[1]
  if k=='lt':return x[0]<x[1]
  if k=='le':return x[0]<=x[1]
  if k in ('offset','add'):return x[0]+x[1]
  if k=='sub':return x[0]-x[1]
  if k=='min':return min(x)
  if k=='max':return max(x)
  if k=='mul':return x[0]*x[1]
  if k=='ratio':
   if not x[1]:raise ValueError('zero denominator')
   return Fraction(x[0],x[1])
  if k=='round':
   if x[1]<=0:raise ValueError('positive rounding unit required')
   return int((x[0]/x[1]+Fraction(1,2))//1)*x[1]
  raise ValueError('invalid operator')
 return ev(e)
def rule(id,source,variables,expr,kind,phase=None):
 if kind not in ('status','permission','obligation','prohibition','state-effect','amount','deemed-event'):raise ValueError('invalid kind')
 if not source or any('law' not in x or 'revision' not in x or 'path' not in x or 'textHash' not in x for x in source):raise ValueError('source required')
 out=type_of(expr,variables)
 if kind!='amount' and out!='bool' or kind=='amount' and out!='money':raise ValueError('effect type mismatch')
 return dict(id=id,source=source,variables=variables,expression=expr,effectKind=kind,phase=phase,outputType=out,semanticStatus='reviewed-partial')
