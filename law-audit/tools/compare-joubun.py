"""Compare third-party extracted reference hypotheses with our independent e-Gov XML.
Source: 条文くん（司法書士法人そうぞう）加工, CC BY 4.0, dataset 2026-12-07
https://huggingface.co/datasets/souzou-office/joubun-kun-law-data
Dates differ: source as_of 2026-11-29; XML selected 2026-12-08.
This validates occurrence wording and structural membership, not correct semantic resolution.
"""
import collections,csv,gzip,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def norm(s):return re.sub(r'\s+','',s or '')
p=Path(sys.argv[1]);z=zipfile.ZipFile(sys.argv[2]);src=sys.argv[3];day=sys.argv[4]
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
for n in z.namelist():
 m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
 if not m:continue
 lid,d,v=m.groups()
 if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
inventory=collections.defaultdict(set)
with gzip.open(p/'provisions.jsonl.gz','rt') as f:
 for l in f:
  lid,rev,scope,path=json.loads(l)
  if not scope.startswith('MainProvision:'):continue
  if tuple(x[0] for x in path) in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]:
   inventory[lid].add(tuple(x[1] for x in path))
cache_id=None;articles={}
def load(lid):
 if lid not in chosen:return {}
 r=E.fromstring(z.read(chosen[lid][2]),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
 result={}
 for ar in r.xpath('LawBody/MainProvision//Article'):
  if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (ar,*ar.iterancestors())):continue
  n=ar.get('Num')
  if n:result[n]=norm(''.join(ar.itertext()))
 return result
counts=collections.Counter();dates=collections.Counter();samples=collections.defaultdict(list);unique=collections.defaultdict(set);eligible=collections.Counter()
with gzip.open(src,'rt') as f,gzip.open(p/'joubun-verified-refs.jsonl.gz','wt',encoding='utf8') as fo:
 for l in f:
  r=json.loads(l);dates[r['as_of']]+=1
  src_law=r['from_law_id'];dst=r.get('to_law_id');art=r.get('target_article');par=r.get('target_paragraph');item=r.get('target_item');q=norm(r['text'])
  if r.get('quoted'):counts['quoted-excluded']+=1;continue
  if not dst or not art:counts['no-article-target']+=1;continue
  if r.get('target_appdx') or not re.fullmatch(r'\d+(?:_\d+)*',str(art)) or (par and not re.fullmatch(r'\d+(?:_\d+)*',str(par))) or (item and (not par or not re.fullmatch(r'\d+(?:_\d+)*',str(item)))):counts['unsupported-target']+=1;continue
  if not r.get('from_article_id') or not r['from_article_id'].startswith(src_law+'_Art'):counts['non-main-source']+=1;continue
  src_a=r['from_article_id'][len(src_law+'_Art'):]
  if not re.fullmatch(r'\d+(?:_\d+)*',src_a):counts['non-main-source']+=1;continue
  if not q or len(q)<2:counts['quote-too-short']+=1;continue
  if src_law!=cache_id:articles=load(src_law);cache_id=src_law
  if src_a not in articles:counts['source-missing']+=1;continue
  if q not in articles[src_a]:counts['quote-not-found']+=1;continue
  k=tuple([str(art)]+([str(par)] if par else [])+([str(item)] if item else []))
  if dst not in chosen:counts['target-law-missing']+=1;continue
  status='exists' if k in inventory[dst] else 'absent-candidate'
  counts[status]+=1;eligible[r['type']+'_'+status]+=1
  unique[dst].add((k,status))
  out=[src_law,src_a,dst,k,status,q,r['type']]
  fo.write(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')
  if len(samples[status])<20:samples[status].append(out)
res={'source':'https://huggingface.co/datasets/souzou-office/joubun-kun-law-data','attribution':'出典: e-Gov法令検索（デジタル庁）。条文くん（司法書士法人そうぞう）が加工 https://huggingface.co/datasets/souzou-office/joubun-kun-law-data（2026-12-07版、CC BY 4.0）。当サイトで照合・集計を追加。','sourceDates':dates,'ourAsOf':day,'counts':counts,'eligibleByType':eligible,'uniqueTargets':sum(map(len,unique.values())),'samples':samples}
(p/'joubun-comparison.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print({k:res[k] for k in ['sourceDates','counts','eligibleByType','uniqueTargets']})
