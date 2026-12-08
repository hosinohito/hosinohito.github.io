"""Durable B4 work queue: preserve every article identity; group exact text only for local wording reuse."""
import collections,gzip,hashlib,json,re,sys
from pathlib import Path
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def nonarticle_group(x):
 # Group by first child of the provision scope; retain all sentences in order.
 path=x['xmlPath'].split('/')
 return '/'.join(path[:5])
def run(articles,nonarticle,out):
 groups=collections.defaultdict(list);counts=collections.Counter();na=collections.defaultdict(list);character_by_hash={}
 for r in rows(articles):
  k=r['textFingerprint'];character_by_hash.setdefault(k,r['characters']);groups[k].append(dict(articleId=r['articleId'],law=r['law'],revision=r['revision'],xmlPath=r['xmlPath'],contextMarked=r['contextMarked'],reviewStatus=r['reviewStatus'],classification=r['classification']))
  counts['article-members']+=1;counts['article-characters']+=r['characters']
 for r in rows(nonarticle):
  k=(r['law'],r['revision'],nonarticle_group(r));na[k].append(r);counts['nonarticle-sentences']+=1
 with gzip.open(out,'wt') as f:
  for key,group in sorted(groups.items()):
   counts['article-local-text-groups']+=1
   counts['article-context-members']+=sum(r['contextMarked'] for r in group)
   # Exact duplicated wording can be read once locally; individual context/target checks are not reused blindly.
   f.write(json.dumps(dict(unitType='article-text-group',id=key,memberCount=len(group),members=group),ensure_ascii=False,separators=(',',':'))+'\n')
  for key,group in sorted(na.items()):
   uid=sha('|'.join(key));counts['nonarticle-source-groups']+=1
   counts['nonarticle-characters']+=sum(len(r['quote']) for r in group)
   f.write(json.dumps(dict(unitType='nonarticle-source-group',id=uid,law=key[0],revision=key[1],xmlPath=key[2],sourceIds=[r['sourceId'] for r in group],memberCount=len(group)),ensure_ascii=False,separators=(',',':'))+'\n')
 counts['unique-article-characters']=sum(character_by_hash.values())
 return {'counts':counts,'pilotCharacterExtrapolationDays':(counts['unique-article-characters']+counts['nonarticle-characters'])/40359*133.231831073761/86400,'estimateScope':'文字数比による一次局所読解の連続稼働相当値。実時間・非条文の単位ごとの記録負担・個別文脈・二次読解・使用枠待ちは別。','note':'Queue is not a reading result. Exact article text groups allow local wording reuse only. Each member keeps a separate context and version; nonarticle units must also be read. First and second readings are marked only when actually performed.'}
if __name__=='__main__':
 r=run(*sys.argv[1:4]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
