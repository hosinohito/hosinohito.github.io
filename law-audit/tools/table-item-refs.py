"""Review absent item references against displayed numbered rows inside paragraphs.
A matching row is evidence to review, not automatically a legal interpretation.
"""
import collections,json,re,sys,zipfile,importlib.util
from functools import lru_cache
from pathlib import Path
from lxml import etree as E
sp=importlib.util.spec_from_file_location('n',Path(__file__).with_name('annex-refs.py'));n=importlib.util.module_from_spec(sp);sp.loader.exec_module(n)
label=re.compile(r'^(['+n.J+r']+)(?:[のノ](['+n.J+r']+))?[\s　]+')
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def rows(root,art,par):
 out=collections.defaultdict(list)
 for p in root.xpath('LawBody/MainProvision//Article[@Num=$a]/Paragraph[@Num=$p]',a=art,p=par):
  if excluded(p):continue
  for i,table in enumerate(p.findall('TableStruct/Table')):
   for j,row in enumerate(table.findall('TableRow')):
    col=row.find('TableColumn')
    if col is None or excluded(row):continue
    t=''.join(col.itertext()).strip();m=label.match(t)
    if not m:continue
    key='_'.join(str(n.num(x)) for x in m.groups() if x is not None)
    out[key].append({'table':i,'row':j,'display':m[0].strip(),'text':re.sub(r'\s+','', ''.join(row.itertext()))[:500]})
 return out
def main():
 p=Path(sys.argv[1]);z=zipfile.ZipFile(sys.argv[2]);data=json.load(open(p/'absent-scope-detail.json'))
 @lru_cache(maxsize=16)
 def root(lid,rev):
  k=lid+'_'+rev
  return E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
 counts=collections.Counter();hits=[];seen=set()
 for x in data:
  path=x['targetPath']
  if x['scopeReview']!='literal-target-absent-all-scopes' or len(path)!=3:continue
  counts['screened']+=1
  k=(x['sourceLaw'],x['sourceArticle'],x['targetLaw'],tuple(path))
  r=rows(root(x['targetLaw'],x['targetRevision']),*path[:2]).get(path[2],[])
  if not r:continue
  counts['matchingRow' if len(r)==1 else 'ambiguousRows']+=1
  if k in seen:continue
  seen.add(k);hits.append({**{a:x[a] for a in ('sourceLaw','sourceArticle','targetLaw','targetPath','reference','sourceRevision','targetRevision','quote')},'rows':r})
 result={'counts':counts,'distinctMatched':len(hits),'candidates':hits}
 (p/'table-item-refs-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts,len(hits))
if __name__=='__main__':main()
