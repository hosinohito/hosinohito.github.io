"""Audit displayed sibling labels separately from XML Num attribute.
Same parent and same displayed label only, not inferred legal invalidity.
"""
import collections,csv,io,json,re,sys,unicodedata,zipfile
from pathlib import Path
from lxml import etree as E
TAGS={'Article':'ArticleTitle','Paragraph':'ParagraphNum','Item':'ItemTitle',**{f'Subitem{i}':f'Subitem{i}Title' for i in range(1,11)}}
def compact(s):return re.sub(r'\s+','',unicodedata.normalize('NFKC',s))
def txt(e):return ''.join(e.itertext()) if e is not None else ''
def excluded(e):return e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true'
def scan(root):
 body=root.find('LawBody')
 if body is None:return
 for si,scope in enumerate(body):
  if scope.tag not in ('MainProvision','SupplProvision','Appdx','AppdxTable','AppdxStyle','AppdxFig','AppdxFormat','AppdxNote'):continue
  scopeTitle=txt(scope.find(scope.tag+'Title')) or scope.get('AmendLawNum') or ''
  for par in scope.iter():
   if any(excluded(x) for x in (par,*par.iterancestors())):continue
   groups=collections.defaultdict(list)
   for c in par:
    if c.tag not in TAGS or excluded(c):continue
    label=compact(txt(c.find(TAGS[c.tag])))
    if not label:continue
    groups[(c.tag,label)].append(c)
   for (tag,label),cs in groups.items():
    if len(cs)<2:continue
    nums=[c.get('Num') for c in cs]
    path=[(e.tag,e.get('Num')) for e in (*reversed(list(par.iterancestors())),par) if e.tag in TAGS]
    yield {'scope':scope.tag,'scopeIndex':si,'scopeTitle':scopeTitle,'parentTag':par.tag,'parentPath':path,'tag':tag,'label':label,'nums':nums,'type':'same-num-and-label' if len(set(nums))==1 else 'different-num-same-label','items':[txt(c)[:350] for c in cs]}
def run():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 counts=collections.Counter();issues=[]
 for lid,(d,v,n) in sorted(chosen.items()):
  r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for row in scan(r):
   row.update(law=lid,title=r.findtext('LawBody/LawTitle'),revision=d+'_'+v)
   counts[row['scope']+'_'+row['type']]+=1;issues.append(row)
 result={'asOf':day,'laws':len(chosen),'counts':dict(counts),'issues':issues}
 (out/'displayed-labels.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8');print(counts,'groups',len(issues))
if __name__=='__main__':run()
