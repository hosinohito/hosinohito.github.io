"""Structural diff of full official e-Gov law_data JSON revisions.
Usage: python revision-diff.py before.json after.json result.json [reference-jsonl.gz]
Reference hypotheses supplied by an optional current snapshot are not historical proof.
"""
import collections,hashlib,gzip,json,re,sys
from pathlib import Path
TAGS={'Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11))}
CONTAINERS={'TableStruct','Table','TableRow','TableColumn','List','Sublist1','Sublist2','Sublist3','Remarks','FigStruct','NoteStruct','StyleStruct','FormatStruct'}
SCOPES={'MainProvision','SupplProvision','Appdx','AppdxTable','AppdxStyle','AppdxFig','AppdxFormat','AppdxNote'}
def walk(n):
 if not isinstance(n,dict):return
 yield n
 for c in n.get('children',[]):yield from walk(c)
def excluded(n):
 a=n.get('attr',{});return n.get('tag') in ('AmendProvision','QuoteStruct') or str(a.get('Delete')).lower()=='true' or str(a.get('Hide')).lower()=='true'
def own(n,top=True):
 if isinstance(n,str):return n
 if not isinstance(n,dict) or excluded(n) or (not top and n.get('tag') in TAGS|{'ArticleTitle','ParagraphNum','ItemTitle',*(f'Subitem{i}Title' for i in range(1,11))}):return ''
 return ''.join(own(x,False) for x in n.get('children',[]))
def compact(s):return re.sub(r'\s+','',s)
def inventory(j):
 body=next(n for n in walk(j['law_full_text']) if n.get('tag')=='LawBody');idx=collections.defaultdict(list)
 def visit(n,scope,path,ordinal=1):
  if not isinstance(n,dict) or excluded(n):return
  tag=n.get('tag')
  if tag not in TAGS and tag not in SCOPES:path=path+((tag,str(ordinal)),)
  if tag in TAGS:
   num=n.get('attr',{}).get('Num')
   if num is None:return
   if tag=='Article':path=()
   path=path+((tag,num),)
   text=compact(own(n));idx[(scope,path)].append(text)
  counts=collections.Counter()
  for c in n.get('children',[]):
   if isinstance(c,dict):counts[c.get('tag')]+=1;visit(c,scope,path,counts[c.get('tag')])
 seen=collections.Counter()
 for n in body.get('children',[]):
  if not isinstance(n,dict) or n.get('tag') not in SCOPES:continue
  tag=n['tag'];attrs=n.get('attr',{});label=attrs.get('AmendLawNum','') or attrs.get('Num','')
  if tag.startswith('Appdx'):
   title=next((c for c in n.get('children',[]) if isinstance(c,dict) and c.get('tag')==tag+'Title'),None)
   if title:label=compact(own(title)) or label
  key=(tag,label);seen[key]+=1;scope=(tag,label,seen[key]);visit(n,scope,())
 return idx
def difference(before,after):
 a,b=inventory(before),inventory(after)
 added=set(b)-set(a);removed=set(a)-set(b)
 olddups={k:len(v) for k,v in a.items() if len(v)>1};newdups={k:len(v) for k,v in b.items() if len(v)>1 and len(v)>olddups.get(k,1)}
 changed=[k for k in a.keys()&b.keys() if a[k]!=b[k]]
 def rec(k,old=None,new=None):return {'scope':k[0],'path':k[1],**({'before':old} if old is not None else {}),**({'after':new} if new is not None else {})}
 oldtext=collections.defaultdict(list);newtext=collections.defaultdict(list)
 for k in removed:
  if len(a[k])==1 and a[k][0]:oldtext[a[k][0]].append(k)
 for k in added:
  if len(b[k])==1 and b[k][0]:newtext[b[k][0]].append(k)
 moved=[{'from':rec(oldtext[t][0]),'to':rec(newtext[t][0]),'sha256':hashlib.sha256(t.encode()).hexdigest()} for t in oldtext.keys()&newtext.keys() if len(oldtext[t])==len(newtext[t])==1]
 result={'beforeRevision':before['revision_info']['law_revision_id'],'afterRevision':after['revision_info']['law_revision_id'],'counts':{'beforePaths':len(a),'afterPaths':len(b),'added':len(added),'removed':len(removed),'modified':len(changed),'newDuplicate':len(newdups),'movedSameTextCandidate':len(moved)},'newDuplicates':[rec(k,a.get(k,[]),b[k]) for k in sorted(newdups)],'removed':[rec(k,a[k]) for k in sorted(removed)],'added':[rec(k,None,b[k]) for k in sorted(added)],'modified':[rec(k,a[k],b[k]) for k in sorted(changed)],'movedSameTextCandidate':moved}
 return result,a,b
def inbound(a,b,lid,refs):
 def keys(index):
  return {tuple(v for t,v in path) for (scope,path),v in index.items() if scope[0]=='MainProvision' and tuple(t for t,v in path) in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]}
 gone=keys(a)-keys(b);dups={tuple(v for t,v in path) for (scope,path),txt in b.items() if scope[0]=='MainProvision' and len(txt)>1 and len(txt)>len(a.get((scope,path),[]))}
 result=collections.Counter();samples=collections.defaultdict(list)
 for l in gzip.open(refs,'rt'):
  src,site,dst,k,status,q,t=json.loads(l)
  if dst!=lid:continue
  k=tuple(k)
  flag='removed-target' if k in gone else 'new-duplicate-target' if k in dups else None
  if flag:
   result[flag]+=1
   if len(samples[flag])<20:samples[flag].append([src,site,dst,k,q,t])
 return {'counts':result,'samples':samples,'scope':'Reference hypotheses extracted from a later corpus; not a historical inbound-reference reconstruction.'}
if __name__=='__main__':
 before=json.load(open(sys.argv[1]));after=json.load(open(sys.argv[2]));result,a,b=difference(before,after)
 if len(sys.argv)>4:result['inbound']=inbound(a,b,after['law_info']['law_id'],sys.argv[4])
 Path(sys.argv[3]).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result['counts'],result.get('inbound',{}).get('counts'))
