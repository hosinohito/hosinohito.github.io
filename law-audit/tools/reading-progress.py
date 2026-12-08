"""Report actual reviewed local-text groups and separate member-context workload."""
import collections,gzip,hashlib,json,sys
from pathlib import Path
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def run(plan,articles,pilot,review_dir):
 lookup={r['articleId']:r['textFingerprint'] for r in rows(articles) if r['reviewStatus'].startswith('local-first-reading-')};done={};status=collections.Counter();actual=collections.Counter()
 for r in json.load(open(pilot))['review']:
  aid=sha(r['law']+'|'+r['revision']+'|'+r['xmlPath']);gid=lookup[aid];done[gid]=r['status'];status[r['status']]+=1;actual['article-representatives-read']+=1
 for f in sorted(Path(review_dir).glob('reading-batch-review-*.json')):
  batch=json.load(open(f))
  for r in batch['rows']:
   uid=r['unitId']
   if uid in done:raise ValueError('duplicate group reading')
   done[uid]=r['status'];status[r['status']]+=1;actual[r['unitType']+'-representatives-read']+=1
 c=collections.Counter();matched=set()
 for x in rows(plan):
  uid=x['id'];c['total-local-groups']+=1;c['total-source-members']+=x['memberCount']
  if uid not in done:continue
  matched.add(uid);c['local-groups-read']+=1;c['source-members-with-identical-local-text-read']+=x['memberCount']
  if x['unitType']=='article-text-group':c['context-marked-member-count-in-read-groups']+=sum(r['contextMarked'] for r in x['members'])
 assert set(done)==matched
 return {'counts':c,'actualRepresentativeReadings':actual,'firstReadingOutcomes':status,'note':'Local reading may be shared for exact same text; the member-specific target/edition/context and separate second readings are not counted complete. Candidate group reviews are tracked separately.'}
if __name__=='__main__':
 r=run(*sys.argv[1:5]);Path(sys.argv[5]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
