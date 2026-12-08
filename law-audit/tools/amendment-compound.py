"""Parse a conservative subset of amendment sequences with explicit/relative paths."""
import copy,importlib.util,json,re,sys
from pathlib import Path
p=Path(__file__).with_name('amendment-text.py');spec=importlib.util.spec_from_file_location('base',p);b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
J=b.J;U=b.unit
unit_nocap=U.replace('(', '(?:').replace('(?:?:','(?:')
token=r'(?:同[条項号](?:'+unit_nocap+r')*|(?:'+unit_nocap+r')+)'
pathre=re.compile(r'(同[条項号])?|'+U)
def path(s,previous):
 m=re.match(r'^同([条項号])',s)
 if m:
  depth='条項号'.index(m[1])+1
  if len(previous)<depth:raise ValueError('relative path without antecedent')
  result=list(previous[:depth]);s=s[m.end():]
 else:result=[]
 for n,kind,tail in re.findall(U,s):
  result.append(({'条':'Article','項':'Paragraph','号':'Item'}[kind],'_'.join(str(b.nums.num(x)) for x in [n,*re.findall(r'の(['+J+r']+)',tail)])))
 if not result or tuple(t for t,n in result) not in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]:raise ValueError('unsupported path '+s)
 return tuple(result)
def parse(text,previous=()):
 text=re.sub(r'\s+','',text);operations=[]
 # A replacement chain may contain commas inside quoted text; consume entire quoted pairs.
 while text:
  t=re.match(r'^('+token+r')(の見出し)?中',text)
  if t and t[1]:
   target=path(t[1],previous);previous=target;text=text[t.end():];heading=bool(t[2])
   while True:
    x=re.match(r'^「([^「」]+)」を「([^「」]*)」に(改める。|改め、|、)',text)
    if not x:raise ValueError('unsupported replacement tail '+text[:30])
    operations.append(('replace',target,x[1],x[2],heading));text=text[x.end():]
    if x[3]!='、':break
   continue
  t=re.match(r'^('+token+r')を('+token+r')と(?:し、|する。)',text)
  if t and t[1] and t[2]:
   src=path(t[1],previous);dst=path(t[2],src);operations.append(('move',src,dst));previous=src;text=text[t.end():];continue
  t=re.match(r'^('+token+r')の次に次の一号を加える。([一二三四五六七八九十百]+)(.+。)$',text)
  if t and t[1]:
   src=path(t[1],previous);dst=src[:-1]+(('Item',str(b.nums.num(t[2]))),);operations.append(('add',src,dst,t[3]));text='';continue
  raise ValueError('unsupported command '+text[:40])
 return operations,previous
def apply(state,operations):
 state=copy.deepcopy(state);changes=[]
 def locate(path):
  keys=[k for k in state if k[0][0]=='MainProvision' and k[1]==path]
  if len(keys)!=1 or len(state[keys[0]])!=1:raise ValueError('nonunique target')
  return keys[0]
 for op in operations:
  kind,source,*args=op;k=locate(source)
  if kind=='replace':
   old,new,heading=args
   candidates=[x for x in state if x[0]==k[0] and (x==k if heading else x[1][:len(source)]==source)]
   hits=[(x,i) for x in candidates for i,t in enumerate(state[x]) for _ in range(t.count(old))]
   if len(hits)!=1:raise ValueError('nonunique replacement')
   x,i=hits[0];state[x][i]=state[x][i].replace(old,new,1)
  elif kind=='move':
   dst=args[0];sub=[x for x in state if x[0]==k[0] and x[1][:len(source)]==source]
   proposed=[(x[0],dst+x[1][len(source):]) for x in sub]
   if any(x in state and x not in sub for x in proposed):raise ValueError('destination occupied')
   vals=[state.pop(x) for x in sub];state.update(zip(proposed,vals))
  else:
   dst,content=args;new=(k[0],dst)
   if new in state:raise ValueError('destination occupied')
   if dst[:-1]!=source[:-1] or int(dst[-1][1])!=int(source[-1][1])+1:raise ValueError('addition numbering mismatch')
   state[new]=[content]
  changes.append(op)
 return state,changes
if __name__=='__main__':
 before,after,source,out=sys.argv[1:];commands=json.load(open(source));ops=[];prior=()
 for cmd in commands:
  x,prior=parse(cmd,prior);ops+=x
 old=b.rev.inventory(json.load(open(before)));expected=b.rev.inventory(json.load(open(after)));state,changes=apply(old,ops)
 touched={x[1][0] for x in ops};diff=[k for k in state.keys()|expected.keys() if k[0][0]=='MainProvision' and k[1][0] in touched and state.get(k)!=expected.get(k)]
 result={'operations':changes,'touchedArticles':sorted(touched),'unmatchedTouchedPaths':len(diff),'differences':diff}
 Path(out).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result)
