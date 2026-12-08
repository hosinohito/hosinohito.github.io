"""Independently recover the exact quote by XML XPath and verify source identifier and text hash."""
import collections,gzip,hashlib,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def run(z,typed):
 groups=collections.defaultdict(list);c=collections.Counter();ids=set();mismatch=[]
 for r in rows(typed):
  sid=r['sourceId'];assert sid not in ids;ids.add(sid)
  groups[(r['law'],r['revision'])].append((sid,r['xmlPath'],r['textHash'],r['quote']))
 for (law,rev),locs in sorted(groups.items()):
  k=law+'_'+rev;root=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for sid,xp,h,q in locs:
   c['typed-quote-nodes']+=1;nodes=root.xpath(xp)
   if len(nodes)!=1:
    c['source-not-unique']+=1;mismatch.append(sid);continue
   # XPath string(.) is independent of the traversal used to build the candidate ledger.
   actual=re.sub(r'\s+','',nodes[0].xpath('string(.)'))
   if actual!=q or sha(actual)!=h or sha(law+'|'+rev+'|'+xp)!=sid:
    c['quote-or-id-mismatch']+=1;mismatch.append(sid);continue
   c['exact-normalized-quote']+=1
 return {'counts':c,'lawRevisionGroups':len(groups),'mismatches':mismatch,'note':'Checks current frozen XML text and source identity, not correctness of candidate type; normalization removes XML formatting whitespace.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['lawRevisionGroups'])
