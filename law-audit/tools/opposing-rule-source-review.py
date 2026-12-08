"""Recover candidate opposing rule source sentences and immediate article context for manual reading."""
import json,sys,zipfile,re,collections
from pathlib import Path
from lxml import etree as E
def compact(s):return re.sub(r'\s+','',''.join(s.itertext()))
def run(z,data):
 cache={};out=[]
 for index,g in enumerate(data['candidateGroups']):
  rows=[]
  for r in g['rules']:
   lid,rev=r['law'],r['revision'];key=lid+'_'+rev
   if key not in cache:cache[key]=E.fromstring(z.read(key+'/'+key+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   root=cache[key];body=root.find('LawBody');scope=body[r['scopeIndex']];path=r['path'];nodes=[scope]
   for tag,num in path:
    if tag=='Article':nodes=[e for n in nodes for e in n.xpath('.//Article[@Num=$n]',n=num)]
    else:nodes=[e for n in nodes for e in n.xpath('./'+tag+'[@Num=$n]',n=num)]
   sentences=[]
   for n in nodes:
    for e in n.xpath('./'+n.tag+'Sentence//Sentence'):
     if e.get('Num')==r['sentence']:sentences.append(e)
   record={**r,'sourceMatches':len(sentences)}
   if len(sentences)==1:record['quote']=compact(sentences[0]);record['xmlPath']=sentences[0].getroottree().getpath(sentences[0])
   rows.append(record)
  title=cache[g['law']+'_'+g['rules'][0]['revision']].findtext('LawBody/LawTitle')
  out.append(dict(index=index,law=g['law'],title=title,topic=g['topic'],action=g['action'],rules=rows))
 return {'groups':out,'counts':dict(groups=len(out),rules=sum(len(x['rules']) for x in out),uniqueSources=sum(r['sourceMatches']==1 for x in out for r in x['rules']))}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),json.load(open(sys.argv[2])));Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
