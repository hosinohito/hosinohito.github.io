"""Independent Kahn topological test and Lean monotonic ranking certificates."""
import collections,gzip,json,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(exist_ok=True)
def tup(x):return tuple(map(tuple,x))
groups=collections.defaultdict(set)
with gzip.open(p/'application-edges.jsonl.gz','rt') as f:
 for l in f:
  lid,rev,scope,a,b=json.loads(l);groups[(lid,rev,scope)].add((tup(a),tup(b)))
forms=set();cyclic=[];acyclic_edges=0
for g,edges in groups.items():
 adj=collections.defaultdict(set);degree=collections.Counter()
 for a,b in edges:
  adj[a].add(b);degree[b]+=1;degree.setdefault(a,0)
 q=collections.deque(sorted(a for a,d in degree.items() if not d));rank={}
 while q:
  a=q.popleft();rank[a]=len(rank)
  for b in sorted(adj[a]):
   degree[b]-=1
   if not degree[b]:q.append(b)
 if len(rank)!=len(degree):cyclic.append({'scope':g,'unranked':len(degree)-len(rank)});continue
 forms.update((rank[a],rank[b]) for a,b in edges);acyclic_edges+=len(edges)
fms=sorted(forms);files=[]
for pos in range(0,len(fms),256):
 name=f'Rank{pos//256:04d}.lean';files.append(name)
 with (out/name).open('w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  f.write('def ranks : List (Nat × Nat) := ['+','.join(f'({a},{b})' for a,b in fms[pos:pos+256])+']\n')
  f.write('theorem increasing : ranks.all (fun (a,b) => a < b) = true := by decide\n')
res={'scopes':len(groups),'acyclicEdges':acyclic_edges,'cyclicScopes':cyclic,'uniqueRankPairs':len(forms),'files':files}
(out/'manifest.json').write_text(json.dumps(res,indent=2));print({k:v if k!='files' else len(v) for k,v in res.items()})
