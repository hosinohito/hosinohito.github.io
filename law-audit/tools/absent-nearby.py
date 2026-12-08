"""Rank absent-reference candidates by literal referenced term in nearby target provisions."""
import collections,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
from functools import lru_cache
p=Path(sys.argv[1]);z=zipfile.ZipFile(sys.argv[2]);audit=json.load(open(sys.argv[3]))['laws'];data=json.load(open(p/'absent-scope-detail.json'))
@lru_cache(maxsize=32)
def load(lid):
 a=audit[lid];k=lid+'_'+a['date']+'_'+a['rev'];root=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
 result=[]
 for ar in root.xpath('LawBody/MainProvision//Article'):
  if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (ar,*ar.iterancestors())):continue
  for para in ar.findall('Paragraph'):
   if para.get('Delete')=='true' or para.get('Hide')=='true':continue
   text=''.join(''.join(s.itertext()) for s in para.findall('ParagraphSentence'))
   result.append((ar.get('Num'),para.get('Num'),re.sub(r'\s+','',text)))
 return result
out=[];seen=set()
for r in data:
 if r['scopeReview']!='literal-target-absent-all-scopes':continue
 q=r['quote'];ref=r['reference'];m=re.search(re.escape(ref)+r'に規定する([一-龯々ァ-ヶー]{3,30})',q)
 if not m:continue
 term=m[1];term=re.sub(r'(?:等|者)$','',term) if len(term)>5 else term
 if len(term)<3:continue
 key=(r['sourceLaw'],r['sourceArticle'],r['targetLaw'],tuple(r['targetPath']),term)
 if key in seen:continue
 seen.add(key);art=r['targetPath'][0];base=int(art.split('_')[0])
 near=[]
 for a,par,t in load(r['targetLaw']):
  if not a or not a.split('_')[0].isdigit() or abs(int(a.split('_')[0])-base)>3:continue
  if term not in t:continue
  score=3 if a==art else 1
  if term+'（' in t or term+'とは' in t:score+=3
  near.append((score,a,par))
 if not near:continue
 near.sort(reverse=True);out.append({'sourceLaw':r['sourceLaw'],'title':r['title'],'sourceArticle':r['sourceArticle'],'targetLaw':r['targetLaw'],'targetTitle':r['targetTitle'],'path':r['targetPath'],'term':term,'nearby':near[:8],'score':near[0][0]})
out.sort(key=lambda x:-x['score']);(p/'absent-nearby.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));print(len(out))
