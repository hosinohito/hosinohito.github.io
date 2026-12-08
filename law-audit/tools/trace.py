"""Trace a known literal through revisions supplied by e-Gov API v2."""
import concurrent.futures as cf,json,re,sys,urllib.request
from pathlib import Path
BASE='https://laws.e-gov.go.jp/api/2/'
def get(path):
 with urllib.request.urlopen(BASE+path,timeout=40) as f:return json.load(f)
def flatten(n):
 if isinstance(n,str):return n
 return ''.join(flatten(c) for c in n.get('children',[]))
def nodes(n,tag):
 if isinstance(n,dict):
  if n.get('tag')==tag:yield n
  for c in n.get('children',[]):yield from nodes(c,tag)
def run(lid,needle):
 rs=get('law_revisions/'+lid)['revisions']
 def search(r):
  rev=r['law_revision_id']
  try:
   x=get('law_data/'+rev)['law_full_text']
   mat=[]
   for main in nodes(x,'MainProvision'):
    for a in nodes(main,'Article'):
     for s in nodes(a,'Sentence'):
      q=flatten(s)
      if needle in q:mat.append([a.get('attr',{}).get('Num'),q])
   return [rev,r.get('amendment_law_id'),r.get('amendment_law_title'),mat]
  except Exception as e:return [rev,r.get('amendment_law_id'),r.get('amendment_law_title'),None,str(e)]
 with cf.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(search,rs))
 return results
if __name__=='__main__':
 lid,needle,out=sys.argv[1:]
 Path(out).write_text(json.dumps(run(lid,needle),ensure_ascii=False,indent=2),encoding='utf8')
