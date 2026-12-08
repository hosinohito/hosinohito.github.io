"""Compute article-level incoming coverage and cycles from the unified candidate ledger.
A cycle or unreferenced article is not a legal fault.
"""
import collections,gzip,importlib.util,json,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('p',Path(__file__).with_name('unified-reference-proofgen.py'));p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
def scc(graph):
 # Iterative Kosaraju, avoiding recursion depth dependence.
 rev=collections.defaultdict(set)
 for a,bs in graph.items():
  for b in bs:rev[b].add(a)
 seen=set();order=[]
 for n in graph:
  if n in seen:continue
  seen.add(n);stack=[(n,iter(graph.get(n,())))]
  while stack:
   v,children=stack[-1]
   try:w=next(children)
   except StopIteration:order.append(v);stack.pop();continue
   if w not in seen:seen.add(w);stack.append((w,iter(graph.get(w,()))))
 seen=set();res=[]
 for n in reversed(order):
  if n in seen:continue
  comp=[];stack=[n];seen.add(n)
  while stack:
   v=stack.pop();comp.append(v)
   for w in rev.get(v,()):
    if w not in seen:seen.add(w);stack.append(w)
  res.append(comp)
 return res
def run(z,ledger,inventory):
 nodes=set();main={};dups=collections.Counter()
 for law,rev,scope,path in p.rows(inventory):
  if len(path)!=1 or path[0][0]!='Article':continue
  kind,si=scope.rsplit(':',1);k=(law,si,path[0][1]);dups[k]+=1;nodes.add(k)
  if kind=='MainProvision':main[law]=si
 groups=collections.defaultdict(dict);c=collections.Counter()
 for r in p.rows(ledger):
  if r['reviewState']!='target-candidate':continue
  hits=set()
  for e in r['evidence']:
   if e['status'] not in ('exists','resolved'):continue
   if (t:=p.norm(e)) is None:continue
   law,si,path=t
   if not path or path[0][0]!='Article':continue
   si=main.get(law) if si=='main' else si;k=(law,si,path[0][1])
   if k in nodes and dups[k]==1:hits.add(k)
  if len(hits)!=1:
   c['source-span-target-not-unique']+=1;continue
  key=(r['sourceLaw'],r['sourceRevision']);sid=r['sourceId'];g=groups[key];g.setdefault(sid,[r['sourceXmlPath'],set()]);g[sid][1].update(hits);c['candidate-reference-spans']+=1
 graph=collections.defaultdict(set);incoming=set();self_ref=set()
 for (law,rev),g in sorted(groups.items()):
  k=law+'_'+rev;root=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody');scopes={s:str(i) for i,s in enumerate(body)}
  for sid,(xp,targets) in g.items():
   x=root.xpath(xp)
   if len(x)!=1:raise ValueError('source not unique')
   a=next(iter(x[0].iterancestors('Article')),None);s=next((e for e in x[0].iterancestors() if e in scopes),None)
   if a is None or s is None:c['nonarticle-source-nodes']+=1;continue
   src=(law,scopes[s],a.get('Num'))
   if src not in nodes or dups[src]!=1:c['ambiguous-source-article']+=1;continue
   for t in targets:
    graph[src].add(t);incoming.add(t)
    if src==t:self_ref.add(src)
 comps=scc(graph);cycles=[a for a in comps if len(a)>1];cycles.sort(key=lambda a:-len(a))
 c['articles']=len(nodes);c['articles-with-incoming']=len(incoming);c['articles-no-incoming']=len(nodes-incoming);c['article-edges']=sum(map(len,graph.values()));c['article-self-reference']=len(self_ref);c['scc-multinode']=len(cycles);c['scc-largest']=len(cycles[0]) if cycles else 0
 return {'counts':c,'largestComponents':[{'size':len(a),'examples':sorted(a)[:12]} for a in cycles[:10]],'note':'Edges are current-version structural target hypotheses, restricted to unique article targets. References can be missed; a cycle, self reference, or no incoming citation is not evidence of legal error.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
