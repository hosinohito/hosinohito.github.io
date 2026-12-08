"""Recover explicitly paired term/definition columns from source XML, with structural provenance.
No claim about legal scope beyond XML parent; do not infer terms from ItemTitle numbering.
"""
import collections,csv,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def compact(e):return re.sub(r'\s+','',''.join(e.itertext())) if e is not None else ''
def parse(node):
 if node.tag!='ItemSentence':return None
 cols=node.findall('Column')
 if len(cols)!=2 or [x.get('Num') for x in cols]!=['1','2']:return None
 a,b=map(compact,cols)
 if not a or len(a)>100 or not b.endswith(('をいう。','を意味する。')):return None
 if any(c in a for c in '。；、'):return None
 return a,b
def run(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 c=collections.Counter();examples=[]
 for lid,(d,v,n) in sorted(chosen.items()):
  root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  groups=collections.defaultdict(list)
  for node in root.xpath('LawBody/MainProvision//ItemSentence[Column]'):
   if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in node.iterancestors()):continue
   c['two-column-candidates']+=1;r=parse(node)
   if r is None:continue
   c['explicit-definition-pairs']+=1
   if lid=='417AC0000000086' and len(examples)<4:
    path=[(x.tag,x.get('Num')) for x in reversed(list(node.iterancestors())) if x.tag in ('Article','Paragraph','Item')]
    examples.append(dict(law=lid,revision=d+'_'+v,path=path,term=r[0],definition=r[1]))
 return {'asOf':day,'laws':len(chosen),'counts':c,'examples':examples,'note':'Exact two-column form and definition ending only. Scope and legal interpretation not inferred.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
