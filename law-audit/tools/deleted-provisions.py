"""Find literal deleted-placeholders in current law XML and reference hypotheses to them."""
import collections,csv,gzip,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
import importlib.util
s=importlib.util.spec_from_file_location('relative',Path(__file__).with_name('relative-refs.py'));rel=importlib.util.module_from_spec(s);s.loader.exec_module(rel)
def own_text(node):
 # Do not incorporate displayed numbering or child provisions.
 tags={'ArticleTitle','ParagraphNum','ItemTitle','ArticleCaption',*rel.TAGS}
 def rec(x,top=False):
  if not top and x.tag in tags:return ''
  return (x.text or '')+''.join(rec(c)+(c.tail or '') for c in x)
 if node.tag=='Article':
  children=[c for c in node if c.tag=='Paragraph' and not rel.excluded(c)]
  if len(children)!=1:return ''
  return own_text(children[0])
 return re.sub(r'\s+','',rec(node,True))
def scan(root):
 for si,scope in enumerate(root.find('LawBody')):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  for a in scope.iter():
   if a.tag not in ('Article','Paragraph','Item') or any(rel.excluded(x) for x in (a,*a.iterancestors())):continue
   if own_text(a)!='削除':continue
   p=tuple((x.tag,x.get('Num')) for x in [*reversed(list(a.iterancestors())),a] if x.tag in rel.TAGS)
   if any(n is None for t,n in p):continue
   yield (scope.tag+':'+str(si),p)
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 deleted=collections.defaultdict(set);counts=collections.Counter()
 for lid,(d,v,n) in sorted(chosen.items()):
  root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for scope,p in scan(root):
   if scope.startswith('MainProvision'):
    deleted[lid].add(tuple(n for t,n in p));counts[p[-1][0]]+=1
 def target(lid,path):
  return next((path[:i] for i in range(1,len(path)+1) if path[:i] in deleted.get(lid,set())),None)
 hits={};by=collections.Counter()
 for file in ['joubun-verified-refs.jsonl.gz','joubun-local-verified.jsonl.gz']:
  with gzip.open(out/file,'rt') as f:
   for line in f:
    lid,art,dst,p,status,q,typ=json.loads(line);p=tuple(p);t=target(dst,p)
    if not t:continue
    # Multiple independent extraction methods can identify the same reference.
    key=(lid,art,dst,p,q)
    if key in hits:continue
    hits[key]={'sourceLaw':lid,'sourceArticle':art,'targetLaw':dst,'target':p,'deletedAncestor':t,'literal':q,'extraction':typ};by[typ]+=1
 result={'asOf':day,'laws':len(chosen),'deletedMainProvisionCounts':counts,'candidateCount':len(hits),'byExtraction':by,'candidates':list(hits.values())}
 (out/'deleted-provisions-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts,len(hits),by)
if __name__=='__main__':main()
