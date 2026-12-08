"""Compare frozen primary-rule annotations with machine candidate types on stratified article sample."""
import collections,gzip,hashlib,json,sys
from pathlib import Path
def run(sample,labels,nodes):
 cases=json.load(open(sample))['rows'];label=json.load(open(labels));ids={}
 for group,indices in label['groups'].items():
  for ix in indices:
   r=cases[ix];sid=hashlib.sha256((r['law']+'|'+r['revision']+'|'+r['xmlPath']).encode()).hexdigest();ids[sid]=(group,ix)
 predicted=collections.defaultdict(set)
 for l in gzip.open(nodes,'rt'):
  r=json.loads(l);sid=r['articleId']
  if sid not in ids:continue
  t=r.get('ruleTypes',{})
  x=set(t.get('broadLabels',[])+t.get('narrowLabels',[]))
  if t.get('terminalLabel'):x.add(t['terminalLabel'])
  if t.get('eventLabel'):x.add('effect')
  if t.get('fallbackLabel') in ('transition-preserved','application','reading-replacement','preserved-effect','release'):x.add('effect')
  if t.get('fallbackLabel')=='delegation' or 'power_candidate'in x:x.add('power')
  predicted[sid].update(x)
 rows=[];counts=collections.defaultdict(collections.Counter);bytype=collections.defaultdict(collections.Counter)
 for sid,(group,ix) in ids.items():
  required=set(label['requiredPrimary'][str(ix)]);obs=predicted[sid];missing=required-obs
  counts[group]['articles']+=1;counts[group]['requiredTypes']+=len(required);counts[group]['foundTypes']+=len(required&obs);counts[group]['allPrimaryTypesPresent']+=not missing
  for t in required:bytype[t]['required']+=1;bytype[t]['found']+=t in obs
  rows.append(dict(index=ix,group=group,articleId=sid,required=sorted(required),observed=sorted(obs),missing=sorted(missing)))
 return {'counts':counts,'byType':bytype,'rows':rows,'note':'Recall of pre-annotated primary article types only. Extra observed types may be valid secondary rules; precision requires source-level review. Sample is stratified, not corpus prevalence estimate.'}
if __name__=='__main__':
 r=run(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'],r['byType'])
