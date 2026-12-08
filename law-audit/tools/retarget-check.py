"""Detect moved, text-identical main provision targets that leave stale literal references.
Exact same-text movement, not an identity theorem; references are same-law hypotheses.
"""
import collections,importlib.util,json,re,sys
from pathlib import Path
def load(name,file):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
diff=load('rev','revision-diff.py');nums=load('num','annex-refs.py');J=nums.J
RX=re.compile(r'第(['+J+r']+)条((?:[のノ]['+J+r']+)*)(?:第(['+J+r']+)項)?')
def references(text):
 for m in RX.finditer(text):
  if not m[3]:continue
  k='_'.join(str(nums.num(s)) for s in [m[1],*re.findall(r'[のノ](['+J+r']+)',m[2])])
  yield (('Article',k),('Paragraph',str(nums.num(m[3])))),m[0]
def unique_main(j):
 a=diff.inventory(j)
 return {path:v[0] for (scope,path),v in a.items() if scope[0]=='MainProvision' and len(v)==1}
def find(before,after):
 a,b=unique_main(before),unique_main(after);old=collections.defaultdict(list);new=collections.defaultdict(list)
 for k,t in a.items():
  if t and k[-1][0]=='Paragraph':old[t].append(k)
 for k,t in b.items():
  if t and k[-1][0]=='Paragraph':new[t].append(k)
 moved={}
 for text in old.keys()&new.keys():
  if len(old[text])!=1 or len(new[text])!=1:continue
  src,dst=old[text][0],new[text][0]
  if src!=dst and src in b and b[src]!=text:moved[src]=dst
 hits=[]
 for path in a.keys()&b.keys():
  if not a[path] or a[path]!=b[path]:continue
  for target,q in references(a[path]):
   if target in moved:
    hits.append({'source':path,'reference':q,'oldTarget':target,'movedTarget':moved[target],'sourceText':a[path],'oldTargetText':a[target],'newAtOldTargetText':b[target],'basis':'same-text-move-and-unchanged-literal'})
 return {'beforeRevision':before['revision_info']['law_revision_id'],'afterRevision':after['revision_info']['law_revision_id'],'movedAndReused':len(moved),'candidates':hits}
if __name__=='__main__':
 x=find(json.load(open(sys.argv[1])),json.load(open(sys.argv[2])));Path(sys.argv[3]).write_text(json.dumps(x,ensure_ascii=False,indent=2));print(x['movedAndReused'],len(x['candidates']))
