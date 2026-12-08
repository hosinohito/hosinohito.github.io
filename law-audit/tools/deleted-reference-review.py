"""Conservative independent text check of deleted-target hypotheses.
Candidate classification only; does not infer whether an old version applies.
"""
import collections,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('d',Path(__file__).with_name('deleted-provisions.py'));d=importlib.util.module_from_spec(s);s.loader.exec_module(d)
s=importlib.util.spec_from_file_location('n',Path(__file__).with_name('annex-refs.py'));n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
J=n.J;R=re.compile(r'第(['+J+r']+)(条|項|号)((?:[のノ]['+J+r']+)*)')
H=re.compile(r'改正前|旧(?:法|令|規則|省令|政令)|従前の例|なお.*効力|施行前|適用の特別措置|経過措置|読み替|読替|とあるのは|トアルハ|ニ於ケル適用')
def path(text):
 parts=[];pos=0
 while (m:=R.match(text,pos)):
  parts.append((m[2],'_'.join(str(n.num(x)) for x in [m[1],*re.findall(r'[のノ](['+J+r']+)',m[3])])))
  pos=m.end()
 return parts,pos
def scan(x,title,source):
 q=x['literal'];dst=x['target'];internal=x['sourceLaw']==x['targetLaw']
 if H.search(source) or re.search(r'(?:旧|新|沖縄の?)'+re.escape(title),source):return 'historical-or-replacement-context',None
 positions=[]
 for m in re.finditer(re.escape(q),source):
  start=m.start()
  if not internal:
   if not re.search(re.escape(title)+r'(?:（[^（）]+）)?$',source[:start]):continue
  elif start!=0:continue
  parts,end=path(source[start:])
  if not parts:continue
  if parts[0][0]=='条':
   p=[v for t,v in parts]
  elif internal and parts[0][0]=='項':
   p=[x['sourceArticle']]+[v for t,v in parts]
  else:continue
  if p!=dst:continue
  if source[start+end:].startswith(('から','及び','又は','若しくは')):continue
  positions.append(source)
 if positions:return 'exact-literal-deleted-target',positions[0]
 return 'unresolved-context',None
def main():
 z=zipfile.ZipFile(sys.argv[1]);p=Path(sys.argv[2]);a=json.loads((p/'deleted-provisions-summary.json').read_text());audit=json.load(open(sys.argv[3]))['laws']
 counts=collections.Counter();out=[]
 from functools import lru_cache
 @lru_cache(maxsize=48)
 def load(lid):
  m=audit[lid];k=lid+'_'+m['date']+'_'+m['rev'];r=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));root=r.find('LawBody');arts=collections.defaultdict(list)
  for ar in root.xpath('MainProvision//Article'):
   if any(d.rel.excluded(x) for x in (ar,*ar.iterancestors())):continue
   for e,_,_ in d.rel.walk(ar):arts[ar.get('Num')].append(re.sub(r'\s+','', ''.join(e.itertext())))
  return root.findtext('LawTitle'),arts
 for x in a['candidates']:
  try:
   source_title,arts=load(x['sourceLaw']);title,_=load(x['targetLaw']);texts=[q for q in arts.get(x['sourceArticle'],[]) if x['literal'] in q]
  except (KeyError,TypeError):texts=[]
  results=[('historical-or-replacement-context',None) if H.search(source_title) or '復帰に伴う' in source_title or '廃止等に関する' in source_title else scan(x,title,t) for t in texts]
  exact=next((q for s,q in results if s=='exact-literal-deleted-target'),None)
  status='exact-literal-deleted-target' if exact else 'historical-or-replacement-context' if results and all(s=='historical-or-replacement-context' for s,q in results) else 'unresolved-context'
  if not texts:status='source-not-found'
  counts[status]+=1
  if exact:out.append(dict(x,sourceTitle=load(x['sourceLaw'])[0],targetTitle=title,quote=exact))
 result={'counts':counts,'exactCandidates':out,'scope':'Literal/source-position screen. Candidate not confirmed legal error.'}
 (p/'deleted-reference-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts)
if __name__=='__main__':main()
