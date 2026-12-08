"""Independently verify selected target two-column definitions against the original XML."""
import collections,gzip,hashlib,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def compact(s):return re.sub(r'\s+','',s)
def run(z,links,inv):
 selected=[r for r in rows(links) if len(r['definedTermCandidates'])==1]
 needed={r['definedTermCandidates'][0][1] for r in selected};index={r['sourceId']:r for r in rows(inv) if r['sourceId'] in needed}
 assert set(index)==needed
 c=collections.Counter();checked={};examples=[]
 for sid,r in index.items():
  k=r['law']+'_'+r['revision'];root=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  nodes=root.xpath(r['xmlPath'])
  if len(nodes)!=1:raise ValueError('nonunique target')
  node=nodes[0];q=compact(''.join(node.itertext()))
  if hashlib.sha256(q.encode()).hexdigest()!=r['textHash']:raise ValueError('target hash mismatch')
  col=node.getparent()
  if col.tag!='Column' or col.get('Num')!='2':raise ValueError('target not second column')
  left=col.getparent().xpath('./Column[@Num="1"]')
  if len(left)!=1:raise ValueError('left term column not unique')
  term=compact(''.join(left[0].itertext()))
  if term!=r['columnTerm']:raise ValueError('target term mismatch')
  checked[sid]=(r['law'],tuple(x[1] for x in r['path']),term)
  c['verified-target-nodes']+=1
 for r in selected:
  term,sid=r['definedTermCandidates'][0];law,path,t=checked[sid]
  prefix=tuple(r['targetPath'])
  if law!=r['targetLaw'] or path[:len(prefix)]!=prefix or term!=t:raise ValueError('target citation mismatch')
  c['verified-citation-targets']+=1
 return {'counts':c,'note':'Every selected term matches the first XML column and the second-column definition source hash within the cited target path. This is source evidence, not an all-context legal interpretation.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
