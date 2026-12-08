# Run from law-audit/ after audit.py: python tools/citation-scan.py /path/to/all_law.zip
import json,zipfile,re,collections,sys
from lxml import etree as E
D=json.load(open('law-audit.json'));L=D['laws'];z=zipfile.ZipFile(sys.argv[1])
norm=lambda x:x.replace('法律','法')
names=collections.defaultdict(set);nums=collections.defaultdict(set)
for lid,l in L.items():names[norm(l['title'])].add(lid);nums[l['no']].add(lid)
trie={}
for name,ids in names.items():
 if len(ids)!=1 or len(name)<6:continue
 n=trie
 for c in name[::-1]:n=n.setdefault(c,{})
 n[None]=next(iter(ids))
def resolve(s):
 n=trie;best=None; s=norm(s)
 for j,c in enumerate(s[::-1]):
  if c not in n:break
  n=n[c]
  if None in n:
   prev=s[-j-2] if len(s)>j+1 else ''
   if not re.match(r'[一-龯々ァ-ヺA-Za-z0-9０-９]',prev):best=n[None]
 return best
rx=re.compile(r'（((?:明治|大正|昭和|平成|令和)[^（）]{2,36}号)）')
out=[];check=0
for lid,l in L.items():
 p=f"{lid}_{l['date']}_{l['rev']}";r=E.fromstring(z.read(f'{p}/{p}.xml'),parser=E.XMLParser(no_network=True,resolve_entities=False,huge_tree=True))
 main=r.find('.//MainProvision')
 if main is None:continue
 for a in main.xpath('.//Article[not(ancestor::AmendProvision) and not(ancestor::QuoteStruct)]'):
  if a.get('Delete')=='true' or a.get('Hide')=='true':continue
  for par in a.findall('Paragraph'):
   for s in par.xpath('.//Sentence[not(ancestor::AmendProvision) and not(ancestor::QuoteStruct)]'):
    t=''.join(s.itertext()).strip()
    for m in rx.finditer(t):
     bynum=nums.get(m[1],set());byname=resolve(t[:m.start()])
     if len(bynum)==1 and byname:
      check+=1; dst=next(iter(bynum))
      if dst!=byname:out.append([lid,a.get('Num'),par.get('Num'),byname,dst,t[max(0,m.start()-90):m.end()+60]])
out=list(dict.fromkeys(tuple(x) for x in out))
print('checked',check,'unique mismatch candidates',len(out))
for a in out[:30]:print(L[a[0]]['title'],a[1:3],L[a[3]]['title'],'<>',L[a[4]]['title'],a[5])
open('citation-scan.json','w').write(json.dumps({'checked':check,'candidates':out},ensure_ascii=False))
