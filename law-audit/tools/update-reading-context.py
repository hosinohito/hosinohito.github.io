"""Extend article context flags when a new source-located citation family is added."""
import collections,gzip,hashlib,json,re,sys
from pathlib import Path
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def run(articles,refs,out):
 ids=set()
 for r in rows(refs):
  if not any(e['family']=='relative-group' for e in r['evidence']):continue
  m=re.match(r'^(.+?/Article(?:\[\d+\])?)(?:/|$)',r['sourceXmlPath'])
  if m:ids.add(hashlib.sha256((r['sourceLaw']+'|'+r['sourceRevision']+'|'+m[1]).encode()).hexdigest())
 c=collections.Counter();seen=set()
 with gzip.open(out,'wt') as f:
  for r in rows(articles):
   if r['articleId'] in ids:
    seen.add(r['articleId'])
    if not r['contextMarked']:c['new-context-marked']+=1;r['contextMarked']=True
   c['total-articles']+=1;c['context-marked']+=r['contextMarked']
   f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
 assert seen==ids
 c['plural-reference-articles']=len(ids)
 return {'counts':c,'note':'Source-local context flag only; reading group identity and results remain unchanged.'}
if __name__=='__main__':
 r=run(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
