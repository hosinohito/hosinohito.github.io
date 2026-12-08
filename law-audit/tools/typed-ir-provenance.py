"""Resolve reviewed IR provenance to canonical XML node IDs.
A reviewed prerequisite may be absent from the surface-rule ledger; report that gap.
"""
import collections,gzip,hashlib,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def run(z,typed,inventory):
 ir=json.load(open(typed));wanted={};cache={};rows=[]
 for rule in ir['rules']:
  for ref in rule['source']:
   k=ref['law']+'_'+ref['revision']
   if k not in cache:cache[k]=E.fromstring(z.read(k+'/'+k+'.xml'))
   root=cache[k];nodes=[root.find('LawBody/MainProvision')]
   for tag,num in ref['path']:
    if tag=='Article':nodes=[x for n in nodes for x in n.xpath('.//Article[@Num=$n]',n=num)]
    else:nodes=[x for n in nodes for x in n.xpath('./'+tag+'[@Num=$n]',n=num)]
   hits=[]
   for node in nodes:
    for sentence in node.xpath('./'+node.tag+'Sentence//Sentence[@Num=$n]',n=ref['sentence']):
     text=re.sub(r'\s+','',''.join(sentence.itertext()))
     if hashlib.sha256(text.encode()).hexdigest()==ref['textHash']:hits.append(sentence)
   if len(hits)!=1:raise ValueError('provenance not unique '+str(ref))
   xp=hits[0].getroottree().getpath(hits[0]);sid=hashlib.sha256((ref['law']+'|'+ref['revision']+'|'+xp).encode()).hexdigest()
   row=dict(ruleId=rule['id'],sourceId=sid,xmlPath=xp,source=ref);rows.append(row);wanted.setdefault(sid,[]).append(row)
 for line in gzip.open(inventory,'rt'):
  x=json.loads(line);sid=x['sourceId']
  if sid in wanted:
   for row in wanted[sid]:
    if x['textHash']!=row['source']['textHash']:raise ValueError('canonical hash mismatch')
    row['surfaceInventoryCategory']=x['category']
 return {'sourceOccurrences':len(rows),'uniqueSourceNodes':len(wanted),'matchedSurfaceInventory':sum('surfaceInventoryCategory'in x for x in rows),'sourceOnly':sum('surfaceInventoryCategory'not in x for x in rows),'rows':rows,'note':'All provenance nodes checked directly; surface inventory omission does not invalidate reviewed source.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print({k:v for k,v in r.items() if k!='rows'})
