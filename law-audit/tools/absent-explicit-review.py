"""Prioritize absent external reference hypotheses only with a literal full law title."""
import collections,gzip,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
p=Path(sys.argv[1]);z=zipfile.ZipFile(sys.argv[2]);audit=json.load(open(sys.argv[3]))['laws'];counts=collections.Counter();hits=[]
def norm(s):return re.sub(r'\s+','',s or '')
from functools import lru_cache
spec=importlib.util.spec_from_file_location('n',Path(__file__).with_name('annex-refs.py'));nums=importlib.util.module_from_spec(spec);spec.loader.exec_module(nums);J=nums.J
rx=re.compile(r'^第(['+J+r']+)条((?:[のノ]['+J+r']+)*)(?:第(['+J+r']+)項)?(?:第(['+J+r']+)号((?:[のノ]['+J+r']+)*))?$')
titles=collections.defaultdict(list)
for item in audit.values():
 t=norm(item['title']);titles[t[-2:]].append(t)
def parse(q):
 m=rx.fullmatch(q)
 if not m:return None
 k='_'.join(str(nums.num(x)) for x in [m[1],*re.findall(r'[のノ](['+J+r']+)',m[2])]);v=[k]
 if m[3]:v.append(str(nums.num(m[3])))
 if m[4]:
  if not m[3]:return None
  v.append('_'.join(str(nums.num(x)) for x in [m[4],*re.findall(r'[のノ](['+J+r']+)',m[5])]))
 return v
@lru_cache(maxsize=24)
def articles(lid):
 l=audit.get(lid)
 if not l:return {}
 k=lid+'_'+l['date']+'_'+l['rev'];r=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(no_network=True,resolve_entities=False,huge_tree=True))
 out=collections.defaultdict(list)
 for a in r.xpath('LawBody/MainProvision//Article'):
  if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (a,*a.iterancestors())):continue
  for s in a.iter('Sentence'):
   if any(x.tag in ('AmendProvision','QuoteStruct') for x in s.iterancestors()):continue
   out[a.get('Num')].append(norm(''.join(s.itertext())))
 return out
for line in gzip.open(p/'joubun-verified-refs.jsonl.gz','rt'):
 src,site,dst,path,status,q,kind=json.loads(line)
 if status!='absent-candidate' or kind!='external':continue
 counts['external-absent-hypotheses']+=1
 l=audit.get(dst)
 if not l:continue
 title=norm(l['title']);no=norm(l['no']);q=norm(q)
 if parse(q)!=path:counts['reference-form-not-independent']+=1;continue
 for s in articles(src).get(site,[]):
  for m in re.finditer(re.escape(q),s):
   pre=s[:m.start()]
   literal=next((x for x in (title+'（'+no+'）',title) if pre.endswith(x)),None)
   if not literal:continue
   before=pre[:-len(literal)]
   title_prefix=before+title
   if any(len(t)>len(title) and title_prefix.endswith(t) for t in titles[title[-2:]]):counts['longer-title-excluded']+=1;continue
   if before.endswith(('旧','改正前の','廃止前の')) or '改正前' in before[-40:] or '読み替' in s or '読替' in s:counts['historic-or-replacement-excluded']+=1;continue
   if before.count('「')>before.count('」') or before.count('『')>before.count('』'):counts['quoted-excluded']+=1;continue
   counts['literal-title-and-target']+=1
   hits.append({'sourceLaw':src,'title':audit[src]['title'],'sourceArticle':site,'targetLaw':dst,'targetTitle':l['title'],'targetPath':path,'reference':q,'quote':s,'sourceRevision':audit[src]['date']+'_'+audit[src]['rev'],'targetRevision':l['date']+'_'+l['rev']})
res={'counts':counts,'candidates':hits}
(p/'absent-explicit-review.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print(counts)
