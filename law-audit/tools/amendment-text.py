"""Parse exact textual replacement commands in official Japanese amendment texts.
Apply only unambiguous commands to a main-provision text inventory; refuse others.
This models the visible provision texts, not a full XML amendment engine.
"""
import argparse,copy,importlib.util,json,re
from pathlib import Path
def load(name,file):
 spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
rev=load('revision','revision-diff.py');nums=load('numerals','annex-refs.py');J=nums.J
unit=r'第(['+J+r']+)(条|項|号)((?:の['+J+r']+)*)'
command=re.compile(r'^((?:'+unit+r')+)中「([^「」]+)」を「([^「」]*)」に改める。$')
def parse(text):
 text=re.sub(r'\s+','',text)
 m=command.fullmatch(text)
 if not m:raise ValueError('unsupported amendment command')
 path=[]
 for n,kind,tail in re.findall(unit,m[1]):
  k='_'.join(str(nums.num(x)) for x in [n,*re.findall(r'の(['+J+r']+)',tail)])
  path.append(({'条':'Article','項':'Paragraph','号':'Item'}[kind],k))
 if tuple(t for t,n in path) not in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]:raise ValueError('unsupported path')
 return {'path':path,'old':m[5],'new':m[6]}
def apply(before,commands):
 state=copy.deepcopy(rev.inventory(before));changes=[];issues=[]
 for i,c in enumerate(commands):
  try:op=parse(c)
  except ValueError as e:issues.append({'command':i+1,'reason':str(e)});continue
  path=tuple(op['path']);parents=[k for k in state if k[0][0]=='MainProvision' and k[1]==path]
  if len(parents)!=1 or len(state[parents[0]])!=1:issues.append({'command':i+1,'reason':'target not unique'});continue
  parent=parents[0];matches=[]
  for k,v in state.items():
   if k[0]==parent[0] and k[1][:len(path)]==path:
    matches.extend((k,n) for n,t in enumerate(v) for _ in range(t.count(op['old'])))
  if len(matches)!=1:issues.append({'command':i+1,'reason':'text occurrence not unique','occurrences':len(matches)});continue
  k,n=matches[0];state[k][n]=state[k][n].replace(op['old'],op['new'],1);changes.append({'command':i+1,'target':k[1],'old':op['old'],'new':op['new']})
 return state,changes,issues
def compare(before,after,commands):
 state,changes,issues=apply(before,commands);expected=rev.inventory(after)
 differences=[k for k in state.keys()|expected.keys() if state.get(k)!=expected.get(k)]
 return {'beforeRevision':before['revision_info']['law_revision_id'],'afterRevision':after['revision_info']['law_revision_id'],'commands':len(commands),'applied':changes,'issues':issues,'unmatchedPaths':len(differences),'unmatchedMainPaths':sum(k[0][0]=='MainProvision' for k in differences),'unmatchedExamples':differences[:10],'inventoryPaths':len(expected)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('before');p.add_argument('after');p.add_argument('commands');p.add_argument('output');a=p.parse_args()
 result=compare(json.load(open(a.before)),json.load(open(a.after)),json.load(open(a.commands)));Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result)
