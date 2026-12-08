"""Freeze a deterministic uniform sample of visible numbered Articles before reading."""
import collections,hashlib,heapq,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('i',Path(__file__).with_name('integrated-rule-inventory.py'));i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def compact(s):return re.sub(r'\s+','',s)
def run(z,day,n=100):
 heap=[];count=0
 for lid,(d,v,name) in sorted(i.choose(z,day).items()):
  rev=d+'_'+v;r=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  title=''.join(r.find('LawBody/LawTitle').itertext())
  for sc in r.xpath('LawBody/MainProvision|LawBody/SupplProvision'):
   for a in sc.iter('Article'):
    if excluded(a):continue
    xp=a.getroottree().getpath(a);sid=hashlib.sha256(('reading-pilot-20261208|'+lid+'|'+rev+'|'+xp).encode()).hexdigest();score=int(sid,16);count+=1
    if len(heap)==n and score>=-heap[0][0]:continue
    content=[]
    for x in a.iter('Sentence'):
     if not excluded(x):content.append(compact(''.join(x.itertext())))
    row=dict(sampleId=sid,law=lid,title=title,revision=rev,xmlPath=xp,article=a.get('Num'),scope=sc.tag,paragraphs=content,characters=sum(map(len,content)))
    heapq.heappush(heap,(-score,sid,row))
    if len(heap)>n:heapq.heappop(heap)
 return dict(seed='reading-pilot-20261208',populationArticles=count,sampleSize=n,rows=[x[2] for x in sorted(heap,reverse=True)])
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['populationArticles'],r['sampleSize'],sum(x['characters'] for x in r['rows']))
