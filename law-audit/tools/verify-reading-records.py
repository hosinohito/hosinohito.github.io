"""Verify reading records against frozen XML and local-group inventory.
Checks identity and coverage only; cannot verify quality of human/AI judgement.
"""
import collections,gzip,hashlib,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E

def sha(t):return hashlib.sha256(t.encode()).hexdigest()
def fingerprint(doc):return sha(json.dumps(doc,ensure_ascii=False,separators=(',',':')))
def rows(p):
 with gzip.open(p,'rt') as f:
  yield from map(json.loads,f)
def visible(e):
 return not any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def run(archive,plan,records):
 d=Path(records);source={}
 for f in sorted(d.glob('reading-batch-review-*.json')):
  review=json.loads(f.read_text());name=review['batchFile']
  assert Path(name).name==name
  batch=json.loads((d/name).read_text())
  records_by_id={r['unitId']:r for r in batch['rows']}
  assert len(records_by_id)==len(batch['rows'])
  assert len(review['rows'])==len(records_by_id)
  assert len({r['unitId'] for r in review['rows']})==len(records_by_id)
  for row in review['rows']:
   uid=row['unitId'];assert uid not in source
   b=records_by_id[uid]
   for field in ('unitId','unitType','memberCount','characters','sourceHash','representative'):assert row[field]==b[field],(uid,field)
   assert row['reason'].strip()
   assert row['status'] in ('candidate','no-local-candidate','no-rule','context-needed','scope-needed')
   source[uid]=row
 needed=set(source);found=set();c=collections.Counter();cache={}
 def document(z,r,article):
  key=r['law']+'_'+r['revision']
  # One cached XML per law; release it when switching laws to bound memory.
  if key not in cache:
   cache.clear();cache[key]=E.fromstring(z.read(key+'/'+key+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  e=cache[key].xpath(r['xmlPath']);assert len(e)==1
  assert not article or e[0].tag=='Article'
  nodes=[s for s in e[0].iter('Sentence') if visible(s) and (article or not any(a.tag=='Article' for a in s.iterancestors()))]
  return [re.sub(r'\s+','',''.join(x.itertext())) for x in nodes],[sha(r['law']+'|'+r['revision']+'|'+x.getroottree().getpath(x)) for x in nodes]
 with zipfile.ZipFile(archive) as z:
  for p in rows(plan):
   uid=p['id']
   if uid not in needed:continue
   r=source[uid];rep=r['representative'];assert r['unitType']==p['unitType'] and r['memberCount']==p['memberCount']
   article=p['unitType']=='article-text-group'
   if article:
    assert any(all(rep[k]==m[k] for k in ('law','revision','xmlPath','articleId')) for m in p['members'])
   else:
    assert all(rep[k]==p[k] for k in ('law','revision','xmlPath'))
   doc,ids=document(z,rep,article)
   assert fingerprint(doc)==r['sourceHash'] and sum(map(len,doc))==r['characters']
   if article:assert fingerprint(doc)==uid
   else:assert ids==p['sourceIds']
   found.add(uid);c['batch-source-identity-exact']+=1
  assert found==needed
  pilot=json.loads((d/'reading-pilot-result.json').read_text())['review']
  manifest=json.loads((d/'reading-pilot-manifest.json').read_text())['rows']
  assert len(pilot)==len(manifest)
  byid={x['sampleId']:x for x in manifest}
  assert len(byid)==len(manifest)
  for r in pilot:
   m=byid[r['sampleId']]
   assert all(r[k]==m[k] for k in ('law','revision','xmlPath'))
   assert sha('reading-pilot-20261208|'+r['law']+'|'+r['revision']+'|'+r['xmlPath'])==r['sampleId']
   doc,_=document(z,r,True)
   assert sum(map(len,doc))==m['characters'] and r['reason'].strip()
   c['pilot-source-identity-and-length']+=1
  for f in sorted(d.glob('reading-batch-*-chunk-plan.json')):
   plan=json.loads(f.read_text());base=f.name.removesuffix('-chunk-plan.json')
   batch=json.loads((d/(base+'.json')).read_text())
   rep=plan['representative'];r=next(x for x in batch['rows'] if x['unitId']==plan['unitId'])
   assert r['sourceHash']==plan['sourceHash'] and r['representative']==rep
   doc,_=document(z,rep,r['unitType']=='article-text-group')
   assert fingerprint(doc)==plan['sourceHash'] and len(doc)==plan['sentenceCount']
   assert sum(map(len,doc))==plan['characters']
   start=0;chunks={}
   for q in plan['chunks']:
    assert q['start']==start and q['end']>start and q['end']<=len(doc)
    assert q['index'] not in chunks
    part=doc[start:q['end']]
    assert fingerprint(part)==q['chunkHash'] and sum(map(len,part))==q['characters']
    chunks[q['index']]=q;start=q['end']
   assert start==len(doc)
   review=json.loads((d/(base+'-chunk-review.json')).read_text())
   assert review['unitId']==plan['unitId'] and review['sourceHash']==plan['sourceHash']
   visited=set()
   for q in review['chunks']:
    idx=q['index'];assert idx not in visited
    assert all(q[k]==chunks[idx][k] for k in ('start','end','characters','chunkHash'))
    assert q['reason'].strip()
    for field in ('candidates','scopeNeeded'):
     assert all(q['start']<=i<q['end'] for i in q.get(field,[]))
    visited.add(idx);c['partial-chunks-linked']+=1;c['partial-chunk-characters']+=q['characters']
   # The ordinary completion record may only exist after all chunks have been read.
   if plan['unitId'] in needed:assert visited==set(chunks)
   context=d/(base+'-context-review.json')
   if context.exists():
    row=json.loads(context.read_text())
    assert row['unitId']==plan['unitId'] and row['sourceHash']==plan['sourceHash'] and row['representative']==rep
    for x in row['rows']:
     assert all(any(chunks[j]['start']<=k<chunks[j]['end'] for j in visited) for k in [x['sentenceIndex'],*x.get('relatedSentenceIndices',[])])
     assert x['reason'].strip() and x['sources']
     c['partial-context-review-linked']+=1
 second=set()
 for f in sorted(d.glob('reading-context-review-*.json')):
  for r in json.loads(f.read_text())['rows']:
   uid=r['unitId'];original=source[uid]
   assert original['sourceHash']==r['sourceHash']
   assert all(original['representative'][k]==r['representative'][k] for k in ('law','revision','xmlPath'))
   assert r['reason'].strip() and r['sources']
   assert uid not in second
   second.add(uid);c['separate-context-reviews-linked']+=1
 return {'counts':c,'note':'Identity and coverage verification; not a semantic adjudication or independent re-reading.'}
if __name__=='__main__':
 r=run(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
