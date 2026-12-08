"""Find same-term different-definition pairs from structured columns.
Scope is structural, not asserted legal applicability.
"""
import collections,csv,io,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('definition-column-links.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def scan(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  x=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if x:
   lid,d,v=x.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 c=collections.Counter();examples=[];metadata=[]
 for lid,(d,v,n) in sorted(chosen.items()):
  root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));g=collections.defaultdict(list)
  for node in root.xpath('LawBody/MainProvision//ItemSentence[Column]'):
   if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in node.iterancestors()):continue
   x=m.parse(node)
   if x is None:continue
   term,meaning=x;c['pairs']+=1
   anc=list(reversed(list(node.iterancestors())));path=tuple((e.tag,e.get('Num')) for e in anc if e.tag in ('Article','Paragraph','Item'))
   scope=tuple((e.tag,e.get('Num')) for e in anc if e.tag in ('Part','Chapter','Section','Subsection','Division'))
   g[term].append(dict(path=path,scope=scope,meaning=meaning))
  for term,rs in g.items():
   if len({r['meaning'] for r in rs})<2:continue
   c['different-definition-groups']+=1
   byscope=collections.defaultdict(list)
   for r in rs:byscope[r['scope']].append(r)
   same=any(len({r['meaning'] for r in xs})>1 for xs in byscope.values())
   c['same-structural-scope' if same else 'different-structural-scope']+=1
   metadata.append(dict(law=lid,title=root.findtext('LawBody/LawTitle'),sameStructuralScope=same,positions=[r['path'] for r in rs]))
   if lid in ('129AC0000000089','417AC0000000086','408AC0000000109','322AC0000000132'):
    examples.append(dict(law=lid,revision=d+'_'+v,term=term,records=rs,sameStructuralScope=same))
 return {'counts':c,'civilExamples':examples,'candidateMetadata':metadata,'note':'Candidates only; chapter location is not the scope of a definition.'}
if __name__=='__main__':
 r=scan(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],len(r['civilExamples']))
