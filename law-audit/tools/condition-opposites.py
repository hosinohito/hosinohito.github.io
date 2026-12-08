"""Explicit complementary predicates among siblings; candidate screen, not semantic proof."""
import collections,gzip,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
sp=importlib.util.spec_from_file_location('q',Path(__file__).with_name('condition-lists.py'));q=importlib.util.module_from_spec(sp);sp.loader.exec_module(q)
pairs=[('であること','でないこと'),('に該当すること','に該当しないこと'),('を有すること','を有しないこと'),('があること','がないこと'),('を満たすこと','を満たさないこと'),('に適合すること','に適合しないこと'),('を受けていること','を受けていないこと'),('していること','していないこと'),('すること','しないこと'),('である場合','でない場合')]
def predicate(s):
 s=re.sub(r'\s+','',s).removesuffix('。')
 if len(s)<6 or any(t in s for t in ('「','『','ただし','又は','若しくは','及び','並びに','それぞれ','当該','同項','前項','同号','前号','各号','以下','次に掲げる')):return
 for pos,neg in sorted(pairs,key=lambda p:max(map(len,p)),reverse=True):
  for suffix,truth in ((pos,True),(neg,False)):
   if s.endswith(suffix) and len(s)>len(suffix):
    return (s[:-len(suffix)],pos),truth
def scan(root):
 for row in q.scan(root):
  if row['status']!='quantified-list':continue
  scope=root.find('LawBody')[row['scopeIndex']]
  node=scope
  # Numbered structural path independently traversed, including unnumbered wrappers.
  for tag,num in row['path']:
   options=[x for x in node.iterdescendants(tag) if x.get('Num')==num and not any(y.tag in q.r.TAGS for y in x.iterancestors() if y is not node and node in y.iterancestors())]
   if len(options)!=1:break
   node=options[0]
  else:
   tag='Item' if node.tag=='Paragraph' else 'Subitem1' if node.tag=='Item' else 'Subitem'+str(int(node.tag[7:])+1) if node.tag.startswith('Subitem') else None
   groups=collections.defaultdict(list)
   for child in node:
    if child.tag!=tag or q.r.excluded(child) or any(x.tag in q.r.TAGS for x in child.iterdescendants()):continue
    text=''.join(''.join(x.itertext()) for x in child if x.tag.endswith('Sentence'));p=predicate(text)
    if p:groups[p[0]].append((p[1],child.get('Num'),text))
   yield row,groups
def main(z,day):
 import csv,io
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for name in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',name)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,name)
 counts=collections.Counter();hits=[]
 for lid,(d,v,name) in sorted(chosen.items()):
  root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for row,groups in scan(root):
   counts['lists']+=1
   for key,entries in groups.items():
    counts['predicates']+=len(entries)
    if {e[0] for e in entries}=={True,False}:
     hits.append(dict(law=lid,title=root.findtext('LawBody/LawTitle'),revision=d+'_'+v,location=row,entries=entries,predicate=key))
 return dict(asOf=day,laws=len(chosen),counts=counts,candidates=hits)
if __name__=='__main__':
 a=main(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(a,ensure_ascii=False,indent=2));print(a['laws'],a['counts'],len(a['candidates']))
