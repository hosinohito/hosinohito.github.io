"""Unify existing source-located reference families by the exact XML sentence and character span.
No fuzzy joining of clipped text. Alternative targets and unresolved positions are retained.
"""
import collections,gzip,hashlib,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def pkey(p):return tuple(tuple(x) for x in p)
def compact(s):return re.sub(r'\s+','',s)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
TAGS={'Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11))}
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def locations(text,ref):
 return [m.start() for m in re.finditer(re.escape(ref),text)] if ref else []
def pos(r,q,family):
 ref=r['reference']
 if family in ('relative-refs','range-refs','annex-refs'):return 0 if q.startswith(ref) else None
 if 'position'in r:
  p=r['position'];return p if q[p:p+len(ref)]==ref else None
 hs=locations(q,ref)
 return hs[0] if len(hs)==1 else None
def normtarget(r,scope,family):
 if family=='range-refs':return {'scopeIndex':scope,'rangeKind':r['kind'],'lo':r['lo'],'hi':r['hi']}
 if family=='annex-refs':return {'annexKey':r['key'],'labels':r['targets']}
 p=r.get('target')
 return {'scopeIndex':scope,'path':p} if p else None
def run(z,directory,out):
 families=('relative-refs','range-refs','annex-refs','context-refs','context-compound-refs')
 groups=collections.defaultdict(list);c=collections.Counter();byfamily=collections.defaultdict(collections.Counter)
 for fam in families:
  for r in rows(directory/(fam+'.jsonl.gz')):
   groups[(r['law'],r['revision'])].append((fam,r));byfamily[fam]['input']+=1
 ledger=collections.defaultdict(list);unresolved=[]
 def add(a,e):
  k=(a['sourceId'],a['offset'],a['end']);ledger[k].append((a,e))
 for r in rows(directory/'canonical-typed-refs.jsonl.gz'):
  byfamily['canonical-typed']['input']+=1
  a={k:r[k] for k in ('sourceId','sourceLaw','sourceRevision','sourceXmlPath','offset','end','reference','textHash')}
  add(a,dict(family='canonical-typed',kind=r['kind'],status=r['status'],targetLaw=r['targetLaw'],target=r['targetPath']));byfamily['canonical-typed']['canonical']+=1
 for (lid,rev),group in sorted(groups.items()):
  k=lid+'_'+rev;root=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));idx=collections.defaultdict(list)
  for si,sc in enumerate(root.find('LawBody')):
   if sc.tag not in ('MainProvision','SupplProvision'):continue
   for s in sc.iter('Sentence'):
    if excluded(s):continue
    p=pkey([(x.tag,x.get('Num','')) for x in reversed(list(s.iterancestors())) if x.tag in TAGS]);q=compact(''.join(s.itertext()))
    idx[(p,q)].append((si,sc.tag,s))
  for fam,r in group:
   q=compact(r['quote']);poss=[t for t in idx.get((pkey(r['path']),q),[]) if ('scopeIndex'not in r or r['scopeIndex']==t[0]) and (fam!='annex-refs' or t[1]=='MainProvision') and ('sentence'not in r or r['sentence']==t[2].get('Num'))]
   if len(poss)!=1:
    reason='source-not-unique' if poss else 'source-not-found';byfamily[fam][reason]+=1;unresolved.append(dict(family=fam,reason=reason,raw=r));continue
   si,tag,s=poss[0];p=pos(r,q,fam)
   if p is None:
    byfamily[fam]['offset-ambiguous']+=1;unresolved.append(dict(family=fam,reason='offset-ambiguous',raw=r));continue
   xp=s.getroottree().getpath(s);a=dict(sourceId=sha(lid+'|'+rev+'|'+xp),sourceLaw=lid,sourceRevision=rev,sourceXmlPath=xp,offset=p,end=p+len(r['reference']),reference=r['reference'],textHash=sha(q))
   e=dict(family=fam,status=r.get('status','resolved'),targetLaw=lid,target=normtarget(r,si,fam));add(a,e);byfamily[fam]['canonical']+=1
 with gzip.open(out,'wt') as f:
  for key,pairs in sorted(ledger.items()):
   a=pairs[0][0]
   if any(p[0]!=a for p in pairs):raise ValueError('same span with conflicting canonical source')
   ev=[p[1] for p in pairs];c['occurrences']+=1;c['evidence-records']+=len(ev)
   if len(ev)>1:c['duplicate-source-span']+=1
   c['multi-family-span']+=len({x['family'] for x in ev})>1
   f.write(json.dumps({**a,'evidence':ev},ensure_ascii=False,separators=(',',':'))+'\n')
 with gzip.open(str(out)+'.unresolved.gz','wt') as f:
  for r in unresolved:f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
 c['unresolved-source-or-offset']=len(unresolved)
 return {'counts':c,'byFamily':byfamily,'note':'Exact spans are occurrence identities; overlapping different-length spans are not merged and competing evidence is retained. Alias and external-comparison records lack full source location and require separate reconciliation.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]));Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
