"""Link explicit same-law penalty references to the independently extracted provision inventory.
Only violation-of-provision syntax; no assessment of a person's liability.
"""
import collections,gzip,importlib.util,json,re,sys
from pathlib import Path
spec=importlib.util.spec_from_file_location('a',Path(__file__).with_name('annex-refs.py'));a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
J=a.J
rx=re.compile(r'^第(['+J+r']+)条((?:の['+J+r']+)*)(?:第(['+J+r']+)項)?(?:第(['+J+r']+)号((?:の['+J+r']+)*))?の規定に違反した者')
def parse(s):
 m=rx.match(s)
 if not m:return None
 k='_'.join(str(a.num(x)) for x in [m[1],*re.findall(r'の(['+J+r']+)',m[2])]);path=[('Article',k)]
 if m[3]:path.append(('Paragraph',str(a.num(m[3]))))
 if m[4]:
  if not m[3]:return None
  path.append(('Item','_'.join(str(a.num(x)) for x in [m[4],*re.findall(r'の(['+J+r']+)',m[5])])))
 return tuple(path),m[0]
def main():
 p=Path(sys.argv[1]);norms=collections.defaultdict(lambda:collections.defaultdict(set));penalties=[];scope_law=collections.defaultdict(set)
 for line in gzip.open(p/'norms.jsonl.gz','rt'):
  r=json.loads(line);k=(r['law'],r['revision'],r['scope']+':'+str(r['scopeIndex']),tuple(map(tuple,r['path'])));norms[k[:3]][k[3]].add(r['normType'])
  if r['normType']=='penalty':penalties.append(r)
 inv=collections.defaultdict(set)
 for line in gzip.open(p/'provisions.jsonl.gz','rt'):
  lid,rev,scope,path=json.loads(line)
  inv[(lid,rev,scope)].add(tuple(map(tuple,path)))
 # Explicit direct violation references in actual penalty-classified text.
 counts=collections.Counter();samples=collections.defaultdict(list);out=p/'penalty-links.jsonl.gz'
 with gzip.open(out,'wt') as f:
  for r in penalties:
   counts['penalty-sentences']+=1
   q=re.sub(r'\s+','',r['quote']);m=parse(q)
   if not m:counts['other-form']+=1;continue
   path,expr=m;lid=r['law'];rev=r['revision'];scope=r['scope']+':'+str(r['scopeIndex'])
   key=(lid,rev,scope)
   if path not in inv[key]:status='local-target-unresolved';types=[]
   else:
    status='target-exists';types=sorted({t for k,ts in norms[key].items() if k[:len(path)]==path for t in ts})
   counts[status]+=1
   for t in types:counts['target-type:'+t]+=1
   rec={'law':lid,'revision':rev,'scope':scope,'source':r['path'],'target':path,'reference':expr,'status':status,'targetTypes':types}
   f.write(json.dumps(rec,ensure_ascii=False)+'\n')
   if len(samples[status])<10:samples[status].append(rec)
 result={'counts':counts,'examples':samples,'scope':'Same-scope sentence-leading explicit violation references only.'}
 (p/'penalty-links-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts)
if __name__=='__main__':main()
