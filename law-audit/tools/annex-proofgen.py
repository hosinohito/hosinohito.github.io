"""Lean proof of unique table-label membership for resolved references.
The title normalization and semantic parsing are outside the theorem.
"""
import gzip,sys,zipfile,json,collections,importlib.util
from pathlib import Path
from lxml import etree as E
spec=importlib.util.spec_from_file_location('a',Path(__file__).with_name('annex-refs.py'))
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
z=zipfile.ZipFile(sys.argv[1]);p=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
groups=collections.defaultdict(set);occ=0
for l in gzip.open(p/'annex-refs.jsonl.gz','rt'):
 r=json.loads(l)
 if r['status']=='exists':groups[(r['law'],r['revision'])].add(r['key']);occ+=1
index={n.split('/')[0]:n for n in z.namelist() if n.endswith('.xml')}
chunks=[]
for i,(g,refs) in enumerate(sorted(groups.items())):
 r=E.fromstring(z.read(index['_'.join(g)]),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
 labels=[]
 for e in r.find('LawBody'):
  if e.tag not in ('Appdx','AppdxTable','AppdxStyle','AppdxFig','AppdxFormat') or e.get('Delete')=='true' or e.get('Hide')=='true':continue
  t=e.find(e.tag+'Title')
  if t is None:continue
  q=a.text(t);m=a.name.match(q)
  if m:labels.append(a.key(m))
  elif e.tag=='AppdxTable' and (m:=a.oldname.match(q)):labels.append(str(a.num(m[1])))
 assert all(labels.count(k)==1 for k in refs),(g,refs,labels)
 # Strings encode normalized labels; every distinct reference must occur exactly once.
 if i%25==0:
  if i:f.close()
  n=f'Annex{i//25:04d}.lean';chunks.append(n);f=open(out/n,'w');f.write('import Std\nset_option maxRecDepth 4096\nset_option maxHeartbeats 0\n')
 f.write(f'-- {g}\ndef labels{i} : List String := '+json.dumps(labels)+'\n')
 f.write(f'def refs{i} : List String := '+json.dumps(sorted(refs))+'\n')
 f.write(f'theorem check{i} : refs{i}.all (fun r => labels{i}.count r == 1) = true := by decide\n')
if groups:f.close()
res={'occurrences':occ,'unique':sum(map(len,groups.values())),'laws':len(groups),'files':chunks}
(out/'manifest.json').write_text(json.dumps(res));print(res)
