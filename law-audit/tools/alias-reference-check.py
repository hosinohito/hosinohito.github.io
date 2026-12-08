"""Verify external law-title and abbreviation hypotheses against selected XML.
Only an exact current title or explicit law-number-backed unrestricted alias is considered.
"""
import collections,csv,gzip,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
spec=importlib.util.spec_from_file_location('delegate',Path(__file__).with_name('delegation-check.py'));d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
alias=re.compile(r'[（(]([^（）()。]+?号)。以下「([^「」]{1,40})」(?:という|と称する)。[）)]')
shadow=re.compile(r'以下[^「」]{0,40}「([^「」]{1,40})」(?:という|と称する)')
def visible(e):
 if d.excluded(e):return ''
 return (e.text or '')+''.join(visible(c)+(c.tail or '') for c in e)
def make_index(z,n,by_number):
 root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody');a={};defs=collections.defaultdict(list);all_defs=collections.Counter()
 main=body.find('MainProvision')
 if main is None:return a,defs
 for ordinal,art in enumerate(main.iter('Article')):
  if any(d.excluded(e) for e in (art,*art.iterancestors())):continue
  k=art.get('Num')
  if k in a:a[k]=None;continue
  paragraphs={}
  for p in art.findall('Paragraph'):
   if d.excluded(p):continue
   pk=p.get('Num')
   if pk in paragraphs:paragraphs[pk]=None;continue
   items={}
   for item in p.findall('Item'):
    if d.excluded(item):continue
    ik=item.get('Num')
    items[ik]=None if ik in items else d.norm(visible(item))
   paragraphs[pk]=(d.norm(visible(p)),items)
   # require explicit law number + full current law title immediately before opening parenthesis.
   bodytext=paragraphs[pk][0]
   all_defs.update(m[1] for m in shadow.finditer(bodytext))
   for m in alias.finditer(bodytext):
    for lid,title in by_number.get(m[1],[]):
     if bodytext[:m.start()].endswith(title):
      defs[m[2]].append((ordinal,lid,k,pk))
  a[k]=(ordinal,paragraphs)
 return a,{k:v for k,v in defs.items() if all_defs[k]==1}
def main():
 z=zipfile.ZipFile(sys.argv[1]);src=sys.argv[2];day=sys.argv[3];audit=json.load(open(sys.argv[4]));out=Path(sys.argv[5])
 titles={k:d.norm(v['title']) for k,v in audit['laws'].items()};by_number=collections.defaultdict(list)
 for lid,v in audit['laws'].items():by_number[d.norm(v['no'])].append((lid,titles[lid]))
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if not m:continue
  lid,dt,v=m.groups()
  if dt<=day and (lid,dt+'_'+v) not in future and (lid not in chosen or (dt,v)>chosen[lid][:2]):chosen[lid]=(dt,v,n)
 counts=collections.Counter();samples=collections.defaultdict(list);unique=set();cached=None;a={};defs={}
 with gzip.open(src,'rt') as f,gzip.open(out/'alias-refs-verified.jsonl.gz','wt') as w:
  for l in f:
   r=json.loads(l)
   if r.get('type')!='varref' or r.get('quoted'):continue
   counts['rows']+=1;lid=r['from_law_id'];dst=r.get('target_law_id');art=(r.get('from_article_id') or '').removeprefix(lid+'_Art');pk=r.get('paragraph');ik=r.get('item');q=d.norm(r.get('text'))
   if lid!=cached:
    a,defs=make_index(z,chosen[lid][2],by_number) if lid in chosen else ({},{});cached=lid
   status='unresolved'
   loc=a.get(art);body=None
   if loc and pk and loc[1].get(pk):
    body=loc[1][pk][1].get(ik) if ik else loc[1][pk][0]
   if body is None:status='source-location-unresolved'
   elif not q or q not in body:status='source-expression-unmatched'
   elif dst not in titles:status='target-law-unavailable'
   elif q==titles[dst]:status='exact-current-title'
   else:
    candidates=defs.get(q,[])
    # Conservative: globally unique full-number definition earlier in article order;
    # same-article definitions are not treated as necessarily prior.
    if len(candidates)==1 and candidates[0][0]<loc[0] and candidates[0][1]==dst:status='prior-explicit-alias'
    elif candidates:status='alias-scope-or-target-unresolved'
    else:status='alias-definition-not-located'
   counts[status]+=1
   if status in ('exact-current-title','prior-explicit-alias'):
    unique.add((lid,dst,q,status));w.write(json.dumps([lid,art,pk,ik,dst,q,status],ensure_ascii=False)+'\n')
   if len(samples[status])<8:samples[status].append([lid,art,pk,ik,dst,q,status])
 result={'asOf':day,'sourceAsOf':'2026-11-29','counts':counts,'uniqueSourceTargetAlias':len(unique),'examples':samples,'attribution':'出典: e-Gov法令検索（デジタル庁）。条文くん（司法書士法人そうぞう）が加工、2026-12-07版、CC BY 4.0。当サイトで照合。'}
 (out/'alias-refs-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts)
if __name__=='__main__':main()
