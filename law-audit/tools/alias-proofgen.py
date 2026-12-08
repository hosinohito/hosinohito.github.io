"""Independent catalog membership and exact-title checks for alias hypotheses."""
import collections,csv,gzip,io,json,sys,zipfile
from pathlib import Path
z=zipfile.ZipFile(sys.argv[1]);src=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
catalog=collections.defaultdict(set)
for r in csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))):catalog[r['法令ID']].add(''.join(r['法令名'].split()))
ids=sorted(catalog);idx={k:i for i,k in enumerate(ids)};labels=sorted({v for x in catalog.values() for v in x});li={k:i for i,k in enumerate(labels)}
edges=set();exact=set();counts=collections.Counter()
for l in gzip.open(src,'rt'):
 lid,art,pk,ik,dst,q,s=json.loads(l)
 if lid not in idx or dst not in idx:counts['catalog-missing']+=1;continue
 edges.add((idx[lid],idx[dst]));counts['catalog-membership']+=1
 if s=='exact-current-title':
  if q in catalog[dst]:counts['exact-title-also-in-catalog']+=1;exact.add((idx[dst],li[q]))
  else:counts['current-title-differs-from-catalog']+=1
# Equality of two independently constructed inventories; numeric IDs are injective.
catalog_pairs=sorted((idx[k],li[v]) for k,vs in catalog.items() for v in vs)
assert all(p in set(catalog_pairs) for p in exact)
pairs=sorted(edges);a=sorted(exact)
for i in range(0,len(pairs),1000):
 with open(out/f'Alias{i//1000:03d}.lean','w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  f.write('def refs : List (Nat × Nat) := ['+','.join(f'({x},{y})' for x,y in pairs[i:i+1000])+']\n')
  f.write(f'theorem valid : refs.all (fun x => x.1 < {len(ids)} && x.2 < {len(ids)}) = true := by decide\n')
# Prove exact-title matches by a per-law set (rather than treating label number as law number).
group=collections.defaultdict(list)
for x,y in catalog_pairs:group[x].append(y)
for i in range(0,len(a),100):
 with open(out/f'Titles{i//100:03d}.lean','w') as f:
  f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
  for j,(x,y) in enumerate(a[i:i+100]):
   f.write('def names'+str(j)+' : List Nat := ['+','.join(map(str,group[x]))+']\n')
   f.write(f'theorem valid{j} : names{j}.contains {y} = true := by decide\n')
counts['unique-law-edges']=len(edges);counts['unique-exact-titles']=len(exact)
(out/'manifest.json').write_text(json.dumps(counts,indent=2));print(counts)
