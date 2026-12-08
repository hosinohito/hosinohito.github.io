"""Identify explicit rounding before/after later arithmetic in the same parent provision.
Candidate dependency, not an interpretation of actual amount calculations.
"""
import collections,csv,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
ROUND=re.compile(r'端数.{0,80}(?:切り捨て|切捨て|切り上げ|切上げ|四捨五入)')
FOLLOW=re.compile(r'当該額に.{0,200}(?:乗じ|加算|除して)')
def classify(q):
 m=ROUND.search(q)
 if not m:return None
 f=FOLLOW.search(q,m.end())
 if not f:return None
 return {'roundStart':m.start(),'roundEnd':m.end(),'subsequentArithmeticStart':f.start(),'subsequentArithmeticEnd':f.end()}
def run(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for name in z.namelist():
  x=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if x:
   lid,d,v=x.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 c=collections.Counter();examples=[];metadata=[]
 for lid,(d,v,name) in sorted(chosen.items()):
  root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for p in root.xpath('LawBody/MainProvision//Paragraph/ParagraphSentence|LawBody/SupplProvision//Paragraph/ParagraphSentence'):
   if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in p.iterancestors()):continue
   q=re.sub(r'\s+','',''.join(p.itertext()));c['paragraphs']+=1
   if ROUND.search(q):c['rounding-paragraphs']+=1
   r=classify(q)
   if r:
    c['rounding-followed-by-arithmetic']+=1
    path=[(x.tag,x.get('Num')) for x in reversed(list(p.iterancestors())) if x.tag in ('Article','Paragraph')]
    scope=next(x for x in p.iterancestors() if x.tag in ('MainProvision','SupplProvision'))
    metadata.append(dict(law=lid,title=root.findtext('LawBody/LawTitle'),revision=d+'_'+v,path=path,scope=scope.tag,scopeIndex=scope.getparent().index(scope),amendLawNum=scope.get('AmendLawNum')))
    if lid=='334AC0000000141':
     path=[(x.tag,x.get('Num')) for x in reversed(list(p.iterancestors())) if x.tag in ('Article','Paragraph')]
     examples.append(dict(law=lid,revision=d+'_'+v,path=path,**r))
 return {'laws':len(chosen),'counts':c,'pensionExamples':examples,'candidateMetadata':metadata,'note':'Only the literal sequence in a single paragraph; not every rounding operation or semantic dependency.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['pensionExamples'])
