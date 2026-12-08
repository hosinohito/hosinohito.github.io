"""Independent e-Gov catalog class and provision membership verification."""
import collections,csv,gzip,io,json,sys,zipfile
from pathlib import Path
z=zipfile.ZipFile(sys.argv[1]);p=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
mapping={'法律':0,'政令':1,'府省令':2,'規則':3,'勅令':4,'憲法':5}
xml={'Act':0,'CabinetOrder':1,'MinisterialOrdinance':2,'Rule':3,'ImperialOrder':4,'Constitution':5}
catalog=collections.defaultdict(set)
for r in csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))):catalog[r['法令ID']].add(mapping[r['法令種別']])
kinds=['政令','省令','財務省令','主務省令','内閣府令','委員会規則','規則','命令','告示']
refs=set();classes=set();counts=collections.Counter();report=collections.Counter()
for line in gzip.open(p/'delegation-verified.jsonl.gz','rt'):
 src,sa,sp,kind,dst,art,par,item,t,status=json.loads(line)
 if status in ('target-location-unresolved','law-unavailable'):continue
 refs.add((dst,tuple(x for x in (art,par,item) if x)))
 if dst not in catalog or len(catalog[dst])!=1 or xml.get(t) not in catalog[dst]:
  counts['catalog-disagreement']+=1;continue
 classes.add((dst,kinds.index(kind),next(iter(catalog[dst])),status));counts['catalog-agrees']+=1
for line in gzip.open(p/'provisions.jsonl.gz','rt'):
 law,rev,scope,path=json.loads(line)
 if scope.startswith('MainProvision:') and tuple(x[0] for x in path) in [('Article',),('Article','Paragraph'),('Article','Paragraph','Item')]:
  refs.discard((law,tuple(x[1] for x in path)))
counts['target-inventory-missing']=len(refs)
assert not refs, list(refs)[:10]
rows=sorted((k,c,s=='instrument-class-compatible') for _,k,c,s in classes if s!='instrument-class-unspecified')
with open(out/'DelegationClasses.lean','w') as f:
 f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\ndef compatible (kind typ : Nat) : Bool := if kind == 0 then typ == 1 else if kind < 5 then typ == 2 else if kind < 7 then typ == 3 else if kind == 7 then (typ == 1 || typ == 2 || typ == 3 || typ == 4) else false\n')
 for i in range(0,len(rows),500):
  f.write(f'def pairs{i} : List (Nat × Nat × Bool) := ['+','.join(f'({k},{c},{str(b).lower()})' for k,c,b in rows[i:i+500])+']\n')
  f.write(f'theorem verify{i} : pairs{i}.all (fun r => compatible r.1 r.2.1 == r.2.2) = true := by decide\n')
counts['distinct-law-kind-type']=len(classes);counts['class-proof-rows']=len(rows)
(out/'manifest.json').write_text(json.dumps(counts,indent=2));print(counts)
