"""Evaluate fixed primary type annotations against the merged candidate ledger."""
import collections,gzip,hashlib,json,sys
from pathlib import Path
def run(sample,lab,ledger):
 rows=json.load(open(sample))['rows'];labels=json.load(open(lab));ids={}
 for group,xs in labels['groups'].items():
  for i in xs:
   r=rows[i];aid=hashlib.sha256((r['law']+'|'+r['revision']+'|'+r['xmlPath']).encode()).hexdigest();ids[aid]=(group,i)
 observed={}
 for l in gzip.open(ledger,'rt'):
  r=json.loads(l)
  if r['articleId'] in ids:observed[r['articleId']]=r
 assert set(ids)==set(observed)
 c=collections.defaultdict(collections.Counter);types=collections.defaultdict(collections.Counter);results=[]
 for aid,(g,i) in ids.items():
  required=set(labels['requiredPrimary'][str(i)]);o=observed[aid];found=set(o['typeCandidates']);missing=required-found
  c[g]['articles']+=1;c[g]['requiredTypes']+=len(required);c[g]['foundTypes']+=len(required&found)
  if not required:c[g]['no-rule-explicit-deletion']+=o['classification']=='explicit-deletion'
  else:c[g]['allRequiredTypesPresent']+=not missing
  for t in required:types[t]['required']+=1;types[t]['found']+=t in found
  results.append(dict(index=i,group=g,required=sorted(required),observed=sorted(found),missing=sorted(missing),classification=o['classification']))
 return {'counts':c,'byType':types,'rows':results,'note':'Recall of frozen primary-type annotations in selected groups; extra candidate types are not automatically errors. Source-level review evaluates candidate labels separately.'}
if __name__=='__main__':
 r=run(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
