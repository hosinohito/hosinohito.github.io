"""Atomic multi-law amendment batch over explicitly selected stage and scopes.
All-occurrence replacement is opt-in and applies only to an unambiguous structural scope.
"""
import copy,importlib.util,json,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('u',Path(__file__).with_name('amendment-unified.py'));u=importlib.util.module_from_spec(s);s.loader.exec_module(u)
def convert(x):
 c=[]
 if x.text:c.append(x.text)
 for y in x:
  c.append(convert(y))
  if y.tail:c.append(y.tail)
 return {'tag':x.tag,'attr':dict(x.attrib),'children':c}
def read(z,lid,rev,expected_title):
 n=lid+'_'+rev;root=E.fromstring(z.read(n+'/'+n+'.xml'))
 if root.findtext('LawBody/LawTitle')!=expected_title:raise ValueError('target title mismatch: '+lid)
 return u.c.b.rev.inventory({'law_full_text':convert(root)})
def apply_op(state,op,all_occurrences=False):
 if not all_occurrences:
  return u.apply(state,[op]),1
 if op[0]!='replace' or op[4] or not op[2]:raise ValueError('invalid all-occurrence operation')
 p,old,new=op[1:4];root=[k for k in state if k[0][0]=='MainProvision' and k[1]==p]
 if len(root)!=1 or len(state[root[0]])!=1:raise ValueError('nonunique scope')
 affected=[k for k in state if k[0]==root[0][0] and k[1][:len(p)]==p]
 if any(len(state[k])!=1 for k in affected):raise ValueError('nonunique descendant')
 count=sum(t.count(old) for k in affected for t in state[k])
 if count==0:raise ValueError('missing replacement anchor')
 result=dict(state)
 for k in affected:result[k]=[t.replace(old,new) for t in state[k]]
 return result,count
def batch(initial,commands,stage):
 state=copy.deepcopy(initial);report=[];prior={}
 for c in commands:
  if c['date']!=stage:continue
  lid=c['lawId']
  if lid not in state:raise ValueError('unknown law '+lid)
  # Relative references are local to this legal target, not to a previous law.
  if 'rewriteLeaf' in c:
   p=tuple(map(tuple,c['rewriteLeaf']['path'])); keys=[k for k in state[lid] if k[0][0]=='MainProvision' and k[1][:len(p)]==p]
   if len(keys)!=1 or keys[0][1]!=p or len(state[lid][keys[0]])!=1:raise ValueError('rewrite requires unique leaf')
   state[lid][keys[0]]=[c['rewriteLeaf']['text']];prior[lid]=p
   report.append({'lawId':lid,'operations':1,'matches':1});continue
  ops,prior[lid]=u.parse(c['command'],prior.get(lid,()))
  counts=[]
  for op in ops:
   state[lid],n=apply_op(state[lid],op,c.get('allOccurrences',False));counts.append(n)
  report.append({'lawId':lid,'operations':len(ops),'matches':sum(counts)})
 return state,report
def compare(z,manifest):
 stage=manifest['stage'];initial={};expected={}
 for row in manifest['targets']:
  lid=row['lawId']
  if lid in initial:raise ValueError('duplicate target')
  initial[lid]=read(z,lid,row['before'],row['title']);expected[lid]=read(z,lid,row['after'],row['title'])
 modified,events=batch(initial,manifest['commands'],stage)
 results=[{'lawId':lid,'operations':sum(r['operations'] for r in events if r['lawId']==lid),'matches':sum(r['matches'] for r in events if r['lawId']==lid)} for lid in initial]
 for r in results:
  lid=r['lawId'];a,b=modified[lid],expected[lid]
  diff=[k for k in a.keys()|b.keys() if k[0][0]=='MainProvision' and a.get(k)!=b.get(k)]
  r['mainPaths']=sum(k[0][0]=='MainProvision' for k in b);r['unmatchedMainPaths']=len(diff);r['sampleDifferences']=sorted(diff)[:10]
 return {'stage':stage,'amendment':manifest['amendment'],'source':manifest['source'],'results':results,'unmatchedMainPaths':sum(r['unmatchedMainPaths'] for r in results)}
if __name__=='__main__':
 result=compare(zipfile.ZipFile(sys.argv[1]),json.load(open(sys.argv[2])));Path(sys.argv[3]).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result)
