"""Verify local paragraph/item target hypotheses that lack target_article.
The source XML paragraph and relative sibling order are independently checked.
Source: 条文くん（司法書士法人そうぞう）加工, CC BY 4.0, 2026-12-07 dataset.
"""
import collections,csv,gzip,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def norm(s):return re.sub(r'\s+','',s or '')
def excluded(e):return e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true'
def load(z,n):
 r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));out={}
 for a in r.xpath('LawBody/MainProvision//Article'):
  if any(excluded(x) for x in (a,*a.iterancestors())):continue
  p={};pdups=set()
  for v in a.findall('Paragraph'):
   if excluded(v):continue
   if v.get('Num') in p:pdups.add(v.get('Num'))
   items=[i for i in v.findall('Item') if not excluded(i)]
   itemkeys=[i.get('Num') for i in items];byitem={i.get('Num'):(norm(''.join(i.itertext())),[norm(''.join(s.itertext())) for s in i.iter('Sentence')]) for i in items}
   p[v.get('Num')]=(norm(''.join(v.itertext())),itemkeys,byitem,[norm(''.join(s.itertext())) for s in v.iter('Sentence')])
  out[a.get('Num')]=(p,pdups)
 return out
def adjacent(seq,source,dst,rel):
 if seq.count(source)!=1 or seq.count(dst)!=1:return False
 return seq.index(dst)-seq.index(source)==(-1 if rel=='PREV' else 1 if rel=='NEXT' else 0)
p=Path(sys.argv[1]);z=zipfile.ZipFile(sys.argv[2]);src=sys.argv[3];day=sys.argv[4]
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
for n in z.namelist():
 m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
 if not m:continue
 lid,d,v=m.groups()
 if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
counts=collections.Counter();types=collections.Counter();samples=collections.defaultdict(list);cache_id=None;articles={}
with gzip.open(src,'rt') as f,gzip.open(p/'joubun-local-verified.jsonl.gz','wt',encoding='utf8') as out:
 for l in f:
  r=json.loads(l)
  if r.get('target_article') or r.get('quoted') or r.get('type')!='internal' or r.get('target_appdx'):continue
  lid=r['from_law_id'];dst=r.get('to_law_id');par=r.get('target_paragraph');item=r.get('target_item')
  if lid!=dst or not (par or item):continue
  rel=r.get('relPos');counts['eligible-hypotheses']+=1
  if rel not in ('NAMED','PREV','NEXT','HERE'):counts['context-dependent-excluded']+=1;continue
  srcid=r.get('from_article_id');q=norm(r.get('text'));sp=r.get('paragraph');si=r.get('item')
  if not srcid or not srcid.startswith(lid+'_Art') or not sp or len(q)<2 or lid not in chosen:counts['source-unresolved']+=1;continue
  art=srcid[len(lid+'_Art'):]
  if not re.fullmatch(r'\d+(?:_\d+)*',art):counts['source-unresolved']+=1;continue
  if cache_id!=lid:articles=load(z,chosen[lid][2]);cache_id=lid
  entry=articles.get(art)
  if not entry:counts['source-unresolved']+=1;continue
  a,pdups=entry
  if sp not in a:counts['source-unresolved']+=1;continue
  if sp in pdups:counts['duplicate-source-excluded']+=1;continue
  body,items,byitem,sentences=a[sp]
  if si and si in byitem:
   if items.count(si)!=1:counts['duplicate-source-excluded']+=1;continue
   body,sentences=byitem[si]
  if q not in body:counts['quote-not-found']+=1;continue
  # Use the article/paragraph at the source only for explicit local hypothesis.
  targetP=par or sp
  if targetP in pdups or (targetP in a and item and a[targetP][1].count(item)>1):counts['duplicate-target-excluded']+=1;continue
  if rel=='NAMED' and not any(s.startswith(q) for s in sentences):counts['named-context-excluded']+=1;continue
  if rel!='NAMED':
   if q.startswith(('前項','次項','本項','この項')):
    if not adjacent(list(a),sp,targetP,rel):counts['relative-order-inconsistent']+=1;continue
   elif q.startswith(('前号','次号','本号','この号')):
    if not si or targetP!=sp or not adjacent(items,si,item,rel):counts['relative-order-inconsistent']+=1;continue
   else:counts['relative-form-unresolved']+=1;continue
  if item and r.get('subitem'): # source subitems can have their own local item contexts
   counts['nested-source-excluded']+=1;continue
  exists=targetP in a and (not item or item in a[targetP][1])
  status='exists' if exists else 'absent-candidate'
  counts[status]+=1;types[rel+'_'+status]+=1
  rec=[lid,art,lid,[art,targetP]+([item] if item else []),status,q,'local-'+rel]
  out.write(json.dumps(rec,ensure_ascii=False,separators=(',',':'))+'\n')
  if len(samples[status])<12:samples[status].append(rec)
result={'asOf':day,'sourceAsOf':'2026-11-29','counts':counts,'types':types,'samples':samples,'source':'https://huggingface.co/datasets/souzou-office/joubun-kun-law-data','attribution':'出典: e-Gov法令検索（デジタル庁）。条文くん（司法書士法人そうぞう）が加工、2026-12-07版、CC BY 4.0。当サイトで独自照合。'}
(p/'joubun-local-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts,types)
