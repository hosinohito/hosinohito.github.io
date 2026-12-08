"""Resolve expressly declared scope for column definitions; do not equate chapter location with legal scope."""
import collections,csv,io,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('definition-column-links.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
sp=importlib.util.spec_from_file_location('n',Path(__file__).with_name('annex-refs.py'));n=importlib.util.module_from_spec(sp);sp.loader.exec_module(n)
DECL=re.compile(r'^(.{1,100}?)において、次の各号に掲げる用語の意義は、当該各号に定めるところによる。$')
def paragraphs(node):
 if node.tag=='Paragraph':
  a=next((x for x in node.iterancestors() if x.tag=='Article'),None)
  return {(a.get('Num'),node.get('Num'))} if a is not None else set()
 return {(a.get('Num'),p.get('Num')) for a in ([node] if node.tag=='Article' else node.xpath('.//Article')) for p in a.findall('Paragraph') if a.get('Delete')!='true' and p.get('Delete')!='true'}
def scope_expression(root,article,paragraph,expr):
 last_item_para=None
 def one(x):
  nonlocal last_item_para
  mi=re.fullmatch(r'(前項)?第(['+n.J+r']+)号((?:の['+n.J+r']+)*)',x)
  if mi:
   if mi[1]:
    ps=article.findall('Paragraph');i=ps.index(paragraph)
    last_item_para=ps[i-1] if i else None
   if last_item_para is None:return None
   ident='_'.join(str(n.num(y)) for y in [mi[2],*re.findall(r'の(['+n.J+r']+)',mi[3])]);items=last_item_para.xpath('./Item[@Num=$n]',n=ident)
   # Return containing paragraph as conservative superset of item scope.
   return paragraphs(last_item_para) if len(items)==1 else None
  if x=='この項':return paragraphs(paragraph)
  mprev=re.fullmatch(r'前(['+n.J+r']*)項',x)
  if mprev:
   count=n.num(mprev[1]) if mprev[1] else 1
   ps=article.findall('Paragraph');i=ps.index(paragraph)
   return set.union(set(),*(paragraphs(p) for p in ps[i-count:i])) if count>0 and i>=count else None
  mp=re.fullmatch(r'第(['+n.J+r']+)項',x)
  if mp:
   ps=article.xpath('./Paragraph[@Num=$n]',n=str(n.num(mp[1])))
   return paragraphs(ps[0]) if len(ps)==1 else None
  if x=='この条':return paragraphs(article)
  if x in ('この章','この節','この款','この目'):
   tag={'この章':'Chapter','この節':'Section','この款':'Subsection','この目':'Division'}[x]
   a=next((y for y in article.iterancestors() if y.tag==tag),None);return paragraphs(a) if a is not None else None
  if x=='次章':
   chapter=next((y for y in article.iterancestors() if y.tag=='Chapter'),None)
   if chapter is None:return None
   siblings=chapter.getparent().findall('Chapter');i=siblings.index(chapter)+1
   return paragraphs(siblings[i]) if i<len(siblings) else None
  ma=re.fullmatch(r'この条から第(['+n.J+r']+)条((?:の['+n.J+r']+)*)まで',x)
  if ma:
   target='_'.join(str(n.num(y)) for y in [ma[1],*re.findall(r'の(['+n.J+r']+)',ma[2])]);arts=root.xpath('.//Article');end=[a for a in arts if a.get('Num')==target]
   if len(end)!=1:return None
   i,j=arts.index(article),arts.index(end[0]);return set.union(set(),*(paragraphs(a) for a in arts[i:j+1])) if i<=j else None
  if x in ('前条','次条'):
   sib=root.xpath('.//Article');i=sib.index(article)+(1 if x=='次条' else -1)
   return paragraphs(sib[i]) if 0<=i<len(sib) else None
  if x in ('この法律','この政令','この省令','この規則','この府令'):return paragraphs(root)
  a=re.fullmatch(r'第(['+n.J+r']+)(章|節|条)',x)
  if a:
   tag={'章':'Chapter','節':'Section','条':'Article'}[a[2]];found=root.xpath('.//'+tag+'[@Num=$n]',n=str(n.num(a[1])))
   return paragraphs(found[0]) if len(found)==1 else None
  return None
 parts=re.split(r'及び|並びに|、',expr);out=set()
 for p in parts:
  v=one(p)
  if not v:return None
  out|=v
 return out
def run(z,src,day):
 data=json.load(open(src));rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for name in z.namelist():
  x=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if x:
   lid,d,v=x.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 c=collections.Counter();results=[];cache={};proofs=[]
 for group in data['candidateMetadata']:
  lid=group['law'];d,v,name=chosen[lid]
  if lid not in cache:cache[lid]=E.fromstring(z.read(name))
  root=cache[lid].find('LawBody/MainProvision');entries=[]
  for p in group['positions']:
   a,b,i=[t[1] for t in p]
   node=root.xpath('.//Article[@Num=$a]/Paragraph[@Num=$b]/Item[@Num=$i]',a=a,b=b,i=i)
   if len(node)!=1:entries.append((p,None,None,None));continue
   node=node[0];par=node.getparent();art=par.getparent();text=m.compact(par.find('ParagraphSentence'));cols=m.parse(node.find('ItemSentence'))
   if cols is None:entries.append((p,None,None,None));continue
   match=DECL.fullmatch(text);scope=scope_expression(root,art,par,match[1]) if match else None
   if not match:
    mt=re.fullmatch(r'(.{1,100}?)について、次の各号に掲げる用語の意義は、それぞれ当該各号に定めるところによる。',text)
    if mt:
     label=mt[1].split('（')[0];sections=[s for s in art.iterancestors() if s.tag=='Section' and (s.findtext('SectionTitle') or '').strip().endswith(label)]
     if len(sections)==1:scope=paragraphs(sections[0]);match=mt
   entries.append((p,scope,cols[1],match[1] if match else None))
  c['groups']+=1
  if any(r[1] is None for r in entries):status='scope-unresolved'
  elif any(a[2]!=b[2] and a[1]&b[1] for i,a in enumerate(entries) for b in entries[i+1:]):status='scope-overlap-review'
  else:status='explicit-disjoint-scopes'
  c[status]+=1
  if status=='explicit-disjoint-scopes':
   index={p:i for i,p in enumerate(sorted(paragraphs(root)))}
   masks=[sum(1<<index[p] for p in e[1]) for e in entries]
   for i,a in enumerate(entries):
    for j,b in enumerate(entries[i+1:],i+1):
     if a[2]!=b[2]:
      proofs.append({'law':lid,'positions':[a[0],b[0]],'left':hex(masks[i]),'right':hex(masks[j])})
  results.append(dict(law=lid,revision=d+'_'+v,positions=group['positions'],status=status,scopeExpressions=[r[3] for r in entries],scopeSizes=[len(r[1]) if r[1] is not None else None for r in entries]))
 return {'counts':c,'results':results,'proofPairs':proofs,'note':'Exact explicit scope declarations or conservative containing-paragraph superset for an explicitly cited item; no assumption that structural chapters imply legal scope.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
