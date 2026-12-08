"""Run structural/text amendment application, post-state comparison, citation impact and effective-date controls together."""
import collections,importlib.util,json,sys,zipfile
from pathlib import Path
def load(n):
 s=importlib.util.spec_from_file_location(n,Path(__file__).with_name(n+'.py'));m=importlib.util.module_from_spec(s);sys.modules[n]=m;s.loader.exec_module(m);return m
b=load('amendment-batch');impact=load('stage-reference-impact');bridge=load('effective-schedule-bridge');u=b.u
def apply_and_check(z,manifest):
 initial={};expected={}
 for r in manifest['targets']:
  lid=r['lawId'];initial[lid]=b.read(z,lid,r['before'],r['title']);expected[lid]=b.read(z,lid,r['after'],r['title'])
 after,events=b.batch(initial,manifest['commands'],manifest['stage'])
 central='323AC0000000025';title='金融商品取引法'
 v1='20270331_508AC0000000064';v2='20270401_508AC0000000064';t1=b.read(z,central,v1,title);t2=b.read(z,central,v2,title)
 lab1=impact.labels(z,central,v1);lab2=impact.labels(z,central,v2)
 rows=[];counts=collections.Counter()
 for lid,s in after.items():
  e=expected[lid];diff=[k for k in s.keys()|e.keys() if k[0][0]=='MainProvision' and s.get(k)!=e.get(k)]
  assert not diff,(lid,diff[:5])
  # The reference comparison is applied to the actual constructed state, not to expected official after-state.
  result=impact.assess(initial[lid],s,t1,t2,lab1,lab2);control=impact.assess(initial[lid],e,t1,t2,lab1,lab2)
  assert result==control
  counts.update(result['counts']);rows.append(dict(lawId=lid,mainPaths=sum(k[0][0]=='MainProvision' for k in e),unmatched=len(diff),referenceCounts=result['counts']))
 return {'amendment':manifest['amendment'],'stage':manifest['stage'],'rows':rows,'operations':sum(x['operations'] for x in events),'matches':sum(x['matches'] for x in events),'referenceCounts':counts,'limitations':'Central target after-state is the official published unimplemented version; 9 source laws are reconstructed by the amendment interpreter.'}
def run(z,folder):
 p=Path(folder);manifest_path=p/'finance-stage-expanded-manifest.json'
 if not manifest_path.exists():manifest_path=p/'finance-stage-expanded.json'
 manifest=json.load(open(manifest_path))
 mult=apply_and_check(z,manifest)
 old=json.load(open(p/'election-pre2021.json'));new=json.load(open(p/'election-fixed.json'))
 elec=u.compare_single_document(old,new,(p/'election-correction.txt').read_text(),'令和三年六月二日法律第五一号','公職選挙法')
 assert elec['unmatchedAllPaths']==0
 dates=bridge.actual(z)
 return {'multilawStage':mult,'fullElectionAmendment':elec,'effectiveOrderControl':dates,'note':'Separate official fixtures establish different grammar and staged cases; not a complete arbitrary bill parser.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['multilawStage']['operations'],sum(x['mainPaths'] for x in r['multilawStage']['rows']),r['multilawStage']['referenceCounts'],r['fullElectionAmendment']['unmatchedAllPaths'])
