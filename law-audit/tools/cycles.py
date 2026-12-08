"""Screen same-law explicit definition dependencies, using only quoted or exactly matching terms."""
import json,gzip,base64,sys,re,collections
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def load(prefix):
 return json.loads(gzip.decompress(base64.b64decode(''.join((p/f'{prefix}{i}.b64').read_text() for i in (0,1)))))
data=load('semantic-data-');laws=load('data-')['laws'];groups=collections.defaultdict(lambda:collections.defaultdict(list))
for i,art,para,term,desc in data['definitions']:
 groups[i][term].append([i,art,para,term,desc])
def tarjan(graph):
 # actual graphs small per law
 index=0;S=[];on=set();idx={};low={};components=[]
 def visit(v):
  nonlocal index
  idx[v]=low[v]=index;index+=1;S.append(v);on.add(v)
  for w in graph[v]:
   if w not in idx:visit(w);low[v]=min(low[v],low[w])
   elif w in on:low[v]=min(low[v],idx[w])
  if low[v]==idx[v]:
   c=[]
   while 1:
    w=S.pop();on.remove(w);c.append(w)
    if w==v:break
   components.append(c)
 for v in graph:
  if v not in idx:visit(v)
 return components
strong=[];weak=[];edges=collections.Counter()
for i,defs in groups.items():
 # Ambiguity: same term with different definitions in multiple scopes. Keep as candidates.
 for mode in ['direct','quoted']:
  graph={t:set() for t in defs}
  for term,rs in defs.items():
   for r in rs:
    d=r[4].strip('。 ')
    if mode=='direct':
     for u in (d,d.strip('「」')): 
      if u in defs:graph[term].add(u)
    else:
     for u in re.findall(r'「([^」]+)」',d):
      if u in defs:graph[term].add(u)
  edges[mode]+=sum(map(len,graph.values()))
  for c in tarjan(graph):
   if len(c)>1 or c[0] in graph[c[0]]:
    item={'law':laws[i][0],'title':laws[i][1],'terms':sorted(c),'edges':[[t,u] for t in c for u in graph[t] if u in c],'definitions':[r for t in c for r in defs[t]],'mode':mode}
    (strong if mode=='direct' else weak).append(item)
result={'lawCount':len(groups),'definitionCount':len(data['definitions']),'edges':dict(edges),'direct':strong,'quoted':weak}
(out/'definition-cycles.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print('laws',len(groups),'edges',edges,'cycles direct',len(strong),'quoted',len(weak))
for x in strong+weak:print(x['title'],x['terms'])
