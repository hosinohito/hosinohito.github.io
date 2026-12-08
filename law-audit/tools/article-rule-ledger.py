"""Type and source coverage by article, with explicit candidate/dependency/unclassified state.
Exact duplicate text is reported only as an opportunity to reuse local reading, not legal applicability.
"""
import collections,gzip,hashlib,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('i',Path(__file__).with_name('integrated-rule-inventory.py'));i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
CTX=re.compile(r'第[一二三四五六七八九十百千〇零0-9]+(?:条|項|号)|前(?:条|項|号)|次(?:条|項|号)|同(?:法|条|項|号)|当該|この(?:法律|法|政令|省令|規則|条|項)|改正前|従前|別表|別に定め')
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def types(comp):
 # Keep distinct components; never turn a candidate power into confirmed authority.
 out={}
 for k in ('terminalLabel','eventLabel','fallbackLabel'):
  if comp.get(k):out[k]=comp[k]
 if comp.get('broadLabels'):out['broadLabels']=comp['broadLabels']
 if comp.get('narrowLabels'):out['narrowLabels']=comp['narrowLabels']
 return out
def run(z,day,inv,edges,refs,pilot,out):
 surface={r['sourceId']:r for r in rows(inv)};deps=collections.defaultdict(set)
 for r in rows(edges):deps[r['from']].add(r['to'])
 depnodes={t for ts in deps.values() for t in ts};refnodes={r['sourceId'] for r in rows(refs)}
 reviewed={x['sampleId']:x for x in json.load(open(pilot))['review']}
 found=set();c=collections.Counter();categories=collections.Counter();duplicates=collections.Counter();nonctx=collections.Counter();review_counts=collections.Counter()
 with gzip.open(out,'wt') as f,gzip.open(out+'.rule-nodes.gz','wt') as rf:
  for lid,(d,v,n) in sorted(i.choose(z,day).items()):
   rev=d+'_'+v;root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody')
   for si,sc in enumerate(body):
    if sc.tag not in ('MainProvision','SupplProvision'):continue
    for a in sc.iter('Article'):
     if excluded(a):continue
     xp=a.getroottree().getpath(a);articleid=sha(lid+'|'+rev+'|'+xp);pilotid=sha('reading-pilot-20261208|'+lid+'|'+rev+'|'+xp);doc=[];labels=collections.Counter();nodeids=[];hasrefs=False;depcount=0;candidatecount=0
     for e in a.iter('Sentence'):
      if excluded(e):continue
      q=i.compact(''.join(e.itertext()));ep=e.getroottree().getpath(e);sid=sha(lid+'|'+rev+'|'+ep);h=sha(q)
      doc.append(q);c['article-sentence-nodes']+=1;hasrefs|=sid in refnodes
      if sid in surface:
       r=surface[sid];assert r['textHash']==h;found.add(sid);candidatecount+=1;cs=r['components'];t=types(cs)
       labels.update([cs['terminalLabel'] or cs['eventLabel'] or cs['fallbackLabel'] or 'nested-or-unclassified'])
       row=dict(sourceId=sid,articleId=articleid,law=lid,revision=rev,xmlPath=ep,textHash=h,quote=q,ruleTypes=t,components=cs,reviewStatus='machine-candidate',dependencies=sorted(deps.get(sid,[])))
      elif sid in depnodes:
       depcount+=1;row=dict(sourceId=sid,articleId=articleid,law=lid,revision=rev,xmlPath=ep,textHash=h,quote=q,reviewStatus='structural-dependency')
      else:continue
      nodeids.append(sid);rf.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
     fingerprint=sha(json.dumps(doc,ensure_ascii=False,separators=(',',':')));duplicates[fingerprint]+=1;ctx=hasrefs or bool(CTX.search(''.join(doc)))
     if not ctx:nonctx[fingerprint]+=1
     state='explicit-deletion' if doc and all(x=='削除' for x in doc) else 'machine-candidate' if candidatecount else 'unclassified'
     categories[state]+=1;c['articles']+=1;c['candidate-nodes-in-articles']+=candidatecount;c['dependency-only-in-articles']+=depcount;c['context-marked-articles']+=ctx
     review='unreviewed'
     if pilotid in reviewed:review='local-first-reading-'+reviewed[pilotid]['status'];review_counts[review]+=1
     row=dict(articleId=articleid,law=lid,revision=rev,scopeIndex=si,xmlPath=xp,num=a.get('Num'),textFingerprint=fingerprint,characters=sum(map(len,doc)),sentenceCount=len(doc),candidateCount=candidatecount,dependencyOnlyCount=depcount,types=labels,sourceNodes=nodeids,contextMarked=ctx,classification=state,reviewStatus=review)
     f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
 c['candidate-nodes-outside-articles']=len(surface)-len(found);c['article-text-unique']=len(duplicates);c['article-text-duplicate-excess']=sum(n-1 for n in duplicates.values());c['context-unmarked-articles']=sum(nonctx.values());c['context-unmarked-text-unique']=len(nonctx);c['context-unmarked-duplicate-excess']=sum(n-1 for n in nonctx.values())
 return {'counts':c,'articleClassifications':categories,'pilotReview':review_counts,'note':'Every visible Article is represented; typed nodes have exact original quotes. Machine candidates are not interpreted rules. Unclassified is not no-rule. Exact duplicate text may reuse local reading only; current applicability and external context require separate checks.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),*sys.argv[2:8]);Path(sys.argv[8]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
