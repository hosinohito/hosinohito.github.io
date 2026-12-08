"""Reproduce integrated audit stages from a frozen source archive and baseline outputs.
Manual reading decisions and official amendment fixtures are inputs, never synthesized.
"""
import argparse, hashlib, json, subprocess, sys, time
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('archive',type=Path);p.add_argument('baseline',type=Path)
 p.add_argument('records',type=Path);p.add_argument('fixtures',type=Path)
 p.add_argument('destination',type=Path);p.add_argument('--stages',nargs='+',choices=['citations','proofs','types','mechanical','amendment','reading'],default=['citations','proofs','types','mechanical','amendment','reading'])
 p.add_argument('--plan-only',action='store_true');p.add_argument('--lean',default='lean');p.add_argument('--resume',action='store_true')
 a=p.parse_args();src=Path(__file__).resolve().parent
 z,b,r,f,o=[x.resolve() for x in (a.archive,a.baseline,a.records,a.fixtures,a.destination)]
 if o in (b,r,f) or any(x in o.parents for x in (b,r,f)):
  p.error('destination must be separate from inputs')
 if not a.plan_only:
  h=hashlib.sha256()
  with z.open('rb') as stream:
   for block in iter(lambda:stream.read(4*1024*1024),b''):h.update(block)
  if h.hexdigest()!='4f8bcec405f4fe9611eeefcc91a6884d4f442a0172f6d435fdb4aae603c28d15':
   p.error('wrong archive snapshot')
  o.mkdir(parents=True,exist_ok=a.resume)
  if 'citations' in a.stages and 'proofs' in a.stages:
   link=o/'provisions.jsonl.gz'
   if not link.exists():link.symlink_to(b/'provisions.jsonl.gz')
 day='20261208';steps=[]
 def cmd(script,*args):
  steps.append([sys.executable,str(src/script),*map(str,args)])
 def summary(name):return o/(name+'.json')
 def gz(name):return o/(name+'.jsonl.gz')
 def dep(name,stage):return gz(name) if stage in a.stages else b/(name+'.jsonl.gz')
 if 'citations' in a.stages:
  cmd('unified-citation-ledger.py',z,b,gz('unified-citation-ledger'),summary('unified-citation-ledger'))
  cmd('external-citation-spans.py',z,day,b,gz('external-citation-spans'),summary('external-citation-spans'))
  cmd('merge-citation-ledgers.py',gz('unified-citation-ledger'),gz('external-citation-spans'),gz('merged-citation-ledger'),summary('merged-citation-ledger'))
  cmd('historical-citation-context.py',z,gz('merged-citation-ledger'),gz('historical-citation-context'),summary('historical-citation-context'))
  cmd('finalize-citation-ledger.py',gz('merged-citation-ledger'),gz('historical-citation-context'),gz('final-citation-ledger'),summary('final-citation-ledger'))
  cmd('relative-group-refs.py',z,day,o)
  cmd('relative-group-ledger.py',z,gz('final-citation-ledger'),gz('relative-group-occurrences'),gz('final-citation-ledger-extended'),summary('relative-group-ledger'))
 if 'proofs' in a.stages:
  cmd('unified-reference-proofgen.py',dep('final-citation-ledger','citations'),b/'provisions.jsonl.gz',o/'unified-proof')
  cmd('explicit-inactive-targets.py',z,day,dep('final-citation-ledger','citations'),gz('explicit-inactive-targets'),summary('explicit-inactive-targets'))
  cmd('deletion-proof-packed.py',gz('explicit-inactive-targets'),b/'provisions.jsonl.gz',o/'deletion-proof')
  cmd('relative-group-proof.py',o if 'citations' in a.stages else b,o/'relative-group-proof')
  for d in ('unified-proof','deletion-proof','relative-group-proof'):cmd('check-lean.py',o/d,'--jobs',4,'--lean',a.lean)
 if 'types' in a.stages:
  cmd('article-rule-ledger.py',z,day,b/'integrated-rule-inventory.jsonl.gz',b/'rule-context-edges.jsonl.gz',dep('final-citation-ledger','citations'),r/'reading-pilot-result.json',gz('article-rule-ledger'),summary('article-rule-ledger'))
  cmd('nonarticle-rule-ledger.py',z,day,b/'integrated-rule-inventory.jsonl.gz',b/'rule-context-edges.jsonl.gz',gz('nonarticle-rule-ledger'),summary('nonarticle-rule-ledger'))
  cmd('norm-predicate-candidates.py',z,day,gz('norm-predicate-candidates'),summary('norm-predicate-candidates'))
  cmd('typed-rule-ledger-merge.py',gz('article-rule-ledger'),str(gz('article-rule-ledger'))+'.rule-nodes.gz',gz('nonarticle-rule-ledger'),gz('norm-predicate-candidates'),gz('typed-rule-ledger'),summary('typed-rule-ledger'))
  cmd('typed-rule-quote-fidelity.py',z,str(gz('typed-rule-ledger'))+'.typed-nodes.gz',summary('typed-rule-quote-fidelity'))
 if 'mechanical' in a.stages:
  cmd('citation-graph-audit.py',z,dep('final-citation-ledger','citations'),b/'provisions.jsonl.gz',summary('citation-graph-audit'))
  cmd('numbering-gaps.py',z,day,summary('numbering-gaps'))
  cmd('defunct-agencies.py',z,day,gz('defunct-agencies'),summary('defunct-agencies'))
  cmd('norm-ranked-pairs.py',b/'norm-span-lattice-v2.jsonl.gz',summary('norm-ranked-pairs-all'),'--all')
 if 'amendment' in a.stages:
  cmd('amendment-audit-suite.py',z,f,summary('amendment-audit-suite'))
  cmd('submitted-bill-regression.py',f,summary('submitted-bill-regression'))
 if 'reading' in a.stages:
  cmd('update-reading-context.py',dep('article-rule-ledger','types'),dep('final-citation-ledger-extended','citations'),gz('article-rule-ledger-context'),summary('reading-context-update'))
  cmd('reading-unit-plan.py',gz('article-rule-ledger-context'),dep('nonarticle-rule-ledger','types'),gz('reading-unit-plan'),summary('reading-unit-plan'))
  cmd('reading-progress.py',gz('reading-unit-plan'),gz('article-rule-ledger-context'),r/'reading-pilot-result.json',r,summary('reading-progress'))
  cmd('verify-reading-records.py',z,gz('reading-unit-plan'),r,summary('reading-record-integrity'))
 if a.plan_only:
  print(json.dumps(steps,ensure_ascii=False,indent=2));return
 manifest={'stages':a.stages,'steps':[],'status':'running'}
 if a.resume:
  previous=json.loads((o/'execution.json').read_text())
  if previous['stages']!=a.stages:p.error('resume stage mismatch')
  for completed,planned in zip(previous['steps'],steps):
   if completed['returncode']:break
   if completed['command']!=planned:p.error('resume command mismatch')
   manifest['steps'].append(completed)
 def save():(o/'execution.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 save()
 for command in steps[len(manifest['steps']):]:
  start=time.monotonic()
  with (o/'execution.log').open('a') as log:
   result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
  manifest['steps'].append({'command':command,'returncode':result.returncode,'seconds':round(time.monotonic()-start,2)})
  if result.returncode:
   manifest['status']='failed';save();return result.returncode
  save()
 manifest['status']='executed';save()
 return 0
if __name__=='__main__':sys.exit(main())
