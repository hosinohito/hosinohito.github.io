"""Extract explicit definitions with a structural scope, compare overlapping definitions.
Different wording alone is not semantic contradiction; narrower scopes may override.
"""
import collections,csv,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
SCOPE='法律|政令|省令|府令|規則|命令|条例|章|節|条|項'
HEADER=re.compile('^この('+SCOPE+r')において[、,]?次の各号に掲げる用語の意義は[、,]?(?:それぞれ)?当該各号に定めるところによる。?$')
INLINE=re.compile('^この('+SCOPE+r')において[、,]?「([^」]{1,80})」とは[、,]?(.+?)(?:をいう。|をいう)$')
ITEM=re.compile(r'^「([^」]{1,80})」とは[、,]?(.+?)(?:をいう。|をいう)$')
ALIAS=re.compile(r'([^。、「」（）]{2,120})（以下この('+SCOPE+r')において「([^」]{1,80})」という。?）')
TAGS={'章':'Chapter','節':'Section','条':'Article','項':'Paragraph'}
def compact(node):return re.sub(r'\s+','',''.join(node.itertext())) if node is not None else ''
def excluded(n):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (n,*n.iterancestors()))
def scope_of(node,kind):
 if kind not in TAGS:return '/'
 target=next((x for x in (node,*node.iterancestors()) if x.tag==TAGS[kind]),None)
 return target.getroottree().getpath(target) if target is not None else None
def parse_items(p):
 for it in p.findall('Item'):
  if excluded(it):continue
  s=it.find('ItemSentence')
  if s is None:continue
  cols=s.findall('Column')
  if len(cols)==2:
   term,desc=map(compact,cols);desc=re.sub(r'をいう。?$','',desc)
   if term and desc and len(term)<=80:yield it,term.strip('「」'),desc
  elif not cols:
   m=ITEM.fullmatch(compact(s))
   if m:yield it,*m.groups()
def definitions(root):
 for p in root.xpath('LawBody/MainProvision//Article/Paragraph'):
  if excluded(p):continue
  src=p.find('ParagraphSentence')
  if src is None:continue
  for s in src.findall('Sentence'):
   q=compact(s);m=HEADER.fullmatch(q)
   if m:
    scope=scope_of(p,m[1])
    if scope is not None:
     for it,term,desc in parse_items(p):yield {'term':term,'description':desc,'scope':scope,'path':it.getroottree().getpath(it),'scopeKind':m[1]}
   else:
    m=INLINE.fullmatch(q)
    if m:
     scope=scope_of(p,m[1])
     if scope is not None:yield {'term':m[2],'description':m[3],'scope':scope,'path':s.getroottree().getpath(s),'scopeKind':m[1]}
  # Explicitly scoped parenthetical aliases in any live sentence under the paragraph.
  for s in p.iter('Sentence'):
   if excluded(s):continue
   q=compact(s)
   if "以下この" not in q:continue
   for m in ALIAS.finditer(q):
    scope=scope_of(s,m[2])
    if scope is not None:
     yield {'term':m[3],'description':m[1],'scope':scope,'path':s.getroottree().getpath(s),'scopeKind':m[2],'form':'alias-candidate','sourceText':q,'offset':m.start()}
def relation(a,b):
 if a==b:return 'same-scope'
 if a=='/' or b=='/' or a.startswith(b+'/') or b.startswith(a+'/'):return 'nested-scope'
def context(g):
 ds=g['definitions']
 if any('/Table' in d['path'] for d in ds):return 'table-context'
 for d in ds:
  if d.get('form')!='alias-candidate':continue
  q=d.get('sourceText','');offset=d.get('offset')
  if offset is None:
   m=next((m for m in ALIAS.finditer(q) if m[1]==d['description'] and m[2]==d['scopeKind'] and m[3]==d['term']),None)
   if m is None:return 'unresolved-alias'
   offset=m.start()
  prefix=q[:offset]
  if prefix.count('「')>prefix.count('」') or prefix.count('『')>prefix.count('』'):return 'quoted-context'
 if ds[0]['path']==ds[1]['path']:return 'same-sentence'
 return 'review'
def review(ds):
 by=collections.defaultdict(list)
 for d in ds:by[d['term']].append(d)
 for term,rs in by.items():
  for i,a in enumerate(rs):
   for b in rs[i+1:]:
    r=relation(a['scope'],b['scope'])
    if r and a['description']!=b['description']:yield {'term':term,'relation':r,'definitions':[a,b]}
def scan(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for name in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 count=collections.Counter();groups=[]
 for lid,(d,v,n) in sorted(chosen.items()):
  r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  ds=list(definitions(r));count['definitions']+=len(ds);count['lawsWithDefinitions']+=bool(ds)
  for g in review(ds):
   g.update(law=lid,revision=d+'_'+v,title=r.findtext('LawBody/LawTitle'));g['context']=context(g);groups.append(g);count[g['relation']]+=1;count[g['context']]+=1
 return {'asOf':day,'laws':len(chosen),'counts':count,'candidates':groups}
if __name__=='__main__':
 res=scan(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(res,ensure_ascii=False,indent=2));print(res['counts'])
