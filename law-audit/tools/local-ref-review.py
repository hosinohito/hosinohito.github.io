"""Read source XML for local reference hypotheses whose inferred key is absent."""
import gzip,json,zipfile,re,collections,csv,io,sys
from pathlib import Path
from lxml import etree as E
z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];p=Path(sys.argv[3])
rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
for n in z.namelist():
 m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
 if m:
  lid,d,v=m.groups()
  if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
rs=[json.loads(l) for l in gzip.open(p/'joubun-local-verified.jsonl.gz','rt') if '"absent-candidate"' in l];c=collections.Counter();out=[]
for r in rs:
 lid,art,dst,key,status,q,t=r;root=E.fromstring(z.read(chosen[lid][2]));contexts=[]
 for a in root.xpath(f'LawBody/MainProvision//Article[@Num="{art}"]'):
  for s in a.iter('Sentence'):
   text=''.join(s.itertext()).strip()
   if not text.startswith(q):continue
   table=any(x.tag.startswith('Table') or x.tag in ('Remarks','AmendProvision') for x in s.iterancestors())
   contexts.append({'table':table,'parentTag':s.getparent().tag,'quote':text[:300]})
 label='table-only' if contexts and all(x['table'] for x in contexts) else 'direct-or-mixed' if contexts else 'source-prefix-unlocated'
 c[label]+=1;out.append({'record':r,'title':root.findtext('LawBody/LawTitle'),'classification':label,'contexts':contexts[:3]})
print(c)
(p/'joubun-local-review.json').write_text(json.dumps({'counts':c,'cases':out},ensure_ascii=False,indent=2))
