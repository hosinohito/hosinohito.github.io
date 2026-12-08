"""Screen identical actor/action across modal types; do not treat permission as contrary duty."""
import gzip,json,collections,sys
from pathlib import Path
def scan(rows):
 groups=collections.defaultdict(list)
 for r in rows:
  if r['type'] not in ('duty','prohibition','exemption','permission','inability') or not r['actor'] or r['hasProviso'] or r['deictic'] or r['otherModal']:continue
  groups[(r['law'],r['scopeIndex'],r['actor'],r['action'])].append(r)
 result=[]
 for key,rs in groups.items():
  modes=sorted({r['type'] for r in rs})
  if len(modes)<2:continue
  substantive=('duty' in modes and ('prohibition' in modes or 'exemption' in modes or 'inability' in modes)) or ('permission' in modes and ('prohibition' in modes or 'inability' in modes))
  result.append({'law':key[0],'scopeIndex':key[1],'actor':key[2],'action':key[3],'modes':modes,
                 'category':'scope-review' if substantive else 'compatible-modal-types',
                 'rules':[dict(type=r['type'],path=r['path'],conditions=r['conditions'],quote=r['quote']) for r in rs]})
 return result
def main():
 p=Path(sys.argv[1])
 with gzip.open(p/'norm-v2.jsonl.gz','rt') as f:res=scan(map(json.loads,f))
 counts=collections.Counter(r['category'] for r in res)
 (p/'norm-modal-pairs.json').write_text(json.dumps({'counts':counts,'groups':res},ensure_ascii=False,indent=2))
 print(counts)
if __name__=='__main__':main()
