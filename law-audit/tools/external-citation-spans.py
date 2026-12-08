"""Reconcile independently produced references with unique visible current XML occurrences.
The external source uses an older corpus; unmatched/ambiguous occurrences are retained as such.
"""
import collections,gzip,hashlib,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('i',Path(__file__).with_name('integrated-rule-inventory.py'));i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
def lines(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def compact(s):return re.sub(r'\s+','',s)
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def source_match(records,q,pk=None,ik=None):
 found=[]
 for s,p,a,t in records:
  if pk is not None and p!=pk:continue
  if ik is not None and a!=ik:continue
  for m in re.finditer(re.escape(q),t):
   found.append((s,t,m.start()))
   if len(found)>1:return None,'ambiguous'
 return (found[0],'unique') if found else (None,'unmatched')
def run(z,day,dir,out):
 groups=collections.defaultdict(list);c=collections.defaultdict(collections.Counter)
 for f in ('joubun-verified-refs','joubun-local-verified','alias-refs-verified'):
  for row in lines(dir/(f+'.jsonl.gz')):
   groups[row[0]].append((f,row));c[f]['input']+=1
 chosen=i.choose(z,day)
 with gzip.open(out,'wt') as o, gzip.open(out+'.unresolved.gz','wt') as u:
  for lid,records in sorted(groups.items()):
   if lid not in chosen:
    for f,r in records:
     c[f]['law-unavailable']+=1;u.write(json.dumps(dict(family=f,reason='law-unavailable',raw=r),ensure_ascii=False)+'\n')
    continue
   d,v,n=chosen[lid];rev=d+'_'+v;root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));main=root.find('LawBody/MainProvision');arts=collections.defaultdict(list)
   if main is not None:
    for a in main.iter('Article'):
     if excluded(a):continue
     for e in a.iter('Sentence'):
      if excluded(e):continue
      p=next((x.get('Num') for x in e.iterancestors('Paragraph')),None);it=next((x.get('Num') for x in e.iterancestors('Item')),None);t=compact(''.join(e.itertext()))
      arts[a.get('Num')].append((e,p,it,t))
   for f,r in records:
    if f=='alias-refs-verified':
     _,art,pk,ik,target,q,status=r;path=None;kind='alias-law';q=compact(q)
    else:
     _,art,target,path,status,q,kind=r;pk=ik=None;q=compact(q)
    if not q:
     c[f]['empty-quote']+=1;u.write(json.dumps(dict(family=f,reason='empty-quote',raw=r),ensure_ascii=False)+'\n');continue
    hit,result=source_match(arts.get(art,[]),q,pk,ik)
    c[f][result]+=1
    if hit is None:
     u.write(json.dumps(dict(family=f,reason=result,raw=r),ensure_ascii=False)+'\n');continue
    e,t,p=hit;xp=e.getroottree().getpath(e);sid=sha(lid+'|'+rev+'|'+xp)
    row=dict(sourceId=sid,sourceLaw=lid,sourceRevision=rev,sourceXmlPath=xp,offset=p,end=p+len(q),reference=q,textHash=sha(t),evidence=dict(family=f,kind=kind,status=status,targetLaw=target,target=path))
    o.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
 return {'counts':c,'note':'External records already had structural target verification; this adds unique current XML source spans. No exact source if wording changed or occurs repeatedly in the source unit. Alias records are law-only targets.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),sys.argv[4]);Path(sys.argv[5]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
