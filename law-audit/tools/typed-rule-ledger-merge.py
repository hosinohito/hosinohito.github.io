"""Merge verified source types with explicit predicate candidates; preserve unresolved alternatives."""
import collections,gzip,hashlib,importlib.util,json,sys
from pathlib import Path
s=importlib.util.spec_from_file_location('l',Path(__file__).with_name('norm-span-lattice-v2.py'));l=importlib.util.module_from_spec(s);s.loader.exec_module(l)
def rows(p):
 with gzip.open(p,'rt') as f:
  for line in f:yield json.loads(line)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def clause(q):
 data=l.segment(q)
 if data is None:return {'status':'unbalanced'}
 _,parts=data;conditions=[];topics=[];last=-1
 for ix,p in enumerate(parts):
  text=l.anchor_surface(p['text'])
  if l.ANCHOR.search(text):
   conditions.append({'endsAt':ix,'possibleStart':list(range(last+1,ix+1)),'connector':l.JOIN.match(text)[1] if l.JOIN.match(text) else None});last=ix
  elif ix<len(parts)-1 and l.TOPIC.search(text):topics.append(ix)
 return {'status':'candidate','segments':parts,'conditionAlternatives':conditions,'topicCandidates':topics}
def old_types(r):
 t=r.get('ruleTypes',{});types=set(t.get('broadLabels',[])+t.get('narrowLabels',[]))
 if t.get('terminalLabel'):types.add(t['terminalLabel'])
 if t.get('eventLabel'):types.add('effect')
 if t.get('fallbackLabel') in ('transition-preserved','application','reading-replacement','preserved-effect','release'):types.add('effect')
 if t.get('fallbackLabel')=='delegation' or 'power_candidate' in types:types.add('power')
 return types
def run(old_articles,old_nodes,old_nonarticle,new,out):
 additions={r['sourceId']:r for r in rows(new)}
 c=collections.Counter();typed_by_article=collections.defaultdict(set);node_count=collections.Counter();typed_ids=collections.defaultdict(list);seen=set();types=collections.Counter()
 with gzip.open(out+'.typed-nodes.gz','wt') as f:
  def emit(row):
   source=row['sourceId'];n=additions.get(source);aid=row.get('articleId');q=row['quote'];h=sha(q)
   if h!=row['textHash']:raise ValueError('quote hash mismatch')
   if n:
    if n['textHash']!=h or n['quote']!=q or n['xmlPath']!=row['xmlPath']:raise ValueError('source merge mismatch')
    seen.add(source);row['predicateCandidates']=n['candidateTypes']
   candidates=old_types(row)|set(row.get('predicateCandidates',{}))
   if not candidates:
    c['non-typed-existing-node']+=1;return
   if source in emitted:raise ValueError('duplicate typed source')
   emitted.add(source);c['typed-source-nodes']+=1;types.update(candidates)
   row['typeCandidates']=sorted(candidates);row['clauseStructure']=clause(q);row['reviewStatus']='machine-candidate'
   if row['clauseStructure']['status']=='candidate':
    c['balanced-clause-candidates']+=1
    if row['clauseStructure']['conditionAlternatives']:c['with-condition-candidates']+=1
    if row['clauseStructure']['topicCandidates']:c['with-topic-candidates']+=1
   else:c['unbalanced-clause-candidates']+=1
   if aid:typed_by_article[aid].update(candidates);node_count[aid]+=1;typed_ids[aid].append(source)
   else:c['typed-nonarticle-nodes']+=1
   f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
  emitted=set()
  for r in rows(old_nodes):emit(r)
  for r in rows(old_nonarticle):
   if r['reviewStatus']!='unclassified' or r['sourceId'] in additions:emit(r)
  overlap=len(seen)
  for sid,r in additions.items():
   if sid in seen:continue
   emit(dict(r,reviewStatus='machine-candidate',ruleTypes={}))
 with gzip.open(out,'wt') as f:
  for r in rows(old_articles):
   aid=r['articleId'];labels=typed_by_article.get(aid,set())
   status='explicit-deletion' if r['classification']=='explicit-deletion' else 'machine-candidate' if labels else 'unclassified'
   c['article-'+status]+=1;r.update(classification=status,typeCandidates=sorted(labels),typedNodeCount=node_count[aid],typedSourceIds=typed_ids.get(aid,[]))
   f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
 c['new-source-nodes']=len(additions);c['new-source-overlap']=overlap
 return {'counts':c,'types':types,'note':'All visible article units remain represented; candidate types, conditions and topics are linked to exact source text. Neither an unclassified unit nor a candidate establishes a legal conclusion.'}
if __name__=='__main__':
 r=run(*sys.argv[1:6]);Path(sys.argv[6]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
