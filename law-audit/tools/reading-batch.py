"""Prepare a bounded next B4 reading batch. This tool never marks a group as read."""
import collections,gzip,hashlib,json,re,sys,zipfile,glob
from pathlib import Path
from lxml import etree as E
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def compact(e):return re.sub(r'\s+','',''.join(e.itertext()))
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def reviewed(articles,pilot,review_dir):
 source={x['articleId']:x['textFingerprint'] for x in rows(articles) if x['reviewStatus'].startswith('local-first-reading-')}
 pilot_result=json.load(open(pilot))
 done={}
 for r in pilot_result['review']:
  aid=sha(r['law']+'|'+r['revision']+'|'+r['xmlPath'])
  if aid not in source:raise ValueError('pilot source not found')
  # Only the local wording read may be shared; context result remains specific.
  done[source[aid]]=True
 for f in Path(review_dir).glob('reading-batch-review-*.json'):
  r=json.load(open(f));batch=Path(review_dir)/r['batchFile'];sources={y['unitId']:y for y in json.load(open(batch))['rows']}
  for x in r['rows']:
   if x['unitId'] not in sources or x['sourceHash']!=sources[x['unitId']]['sourceHash']:raise ValueError('review source mismatch')
   if x.get('status') not in ('no-local-candidate','context-needed','candidate','no-rule','scope-needed'):raise ValueError('unrecognized review state')
   if not x.get('reason'):raise ValueError('missing read reason')
   done[x['unitId']]=True
 return done
def prepare(z,plan,done,max_units,max_chars):
 batch=[];size=0;cache={}
 def get(law,rev):
  key=law+'_'+rev
  if key not in cache:cache[key]=E.fromstring(z.read(key+'/'+key+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  return cache[key]
 for r in rows(plan):
  if r['id'] in done:continue
  if r['unitType']=='article-text-group':
   a=r['members'][0];root=get(a['law'],a['revision']);loc=root.xpath(a['xmlPath'])
   if len(loc)!=1:raise ValueError('source not unique')
   doc=[compact(s) for s in loc[0].iter('Sentence') if not excluded(s)]
   assert sha(json.dumps(doc,ensure_ascii=False,separators=(',',':')))==r['id']
   out=dict(unitId=r['id'],unitType=r['unitType'],memberCount=r['memberCount'],representative=a,sourceText=doc,contextMemberCount=sum(x['contextMarked'] for x in r['members']))
  else:
   root=get(r['law'],r['revision']);loc=root.xpath(r['xmlPath'])
   if len(loc)!=1:raise ValueError('nonarticle source not unique')
   doc=[];ids=[]
   for e in loc[0].iter('Sentence'):
    if excluded(e) or any(a.tag=='Article' for a in e.iterancestors()):continue
    doc.append(compact(e));xp=e.getroottree().getpath(e);ids.append(sha(r['law']+'|'+r['revision']+'|'+xp))
   assert ids==r['sourceIds']
   out=dict(unitId=r['id'],unitType=r['unitType'],memberCount=r['memberCount'],representative={k:r[k] for k in ('law','revision','xmlPath')},sourceText=doc,contextMemberCount=None)
  chars=sum(map(len,doc))
  if batch and (len(batch)>=max_units or size+chars>max_chars):break
  size+=chars
  out['characters']=chars;out['sourceHash']=sha(json.dumps(doc,ensure_ascii=False,separators=(',',':')));out['title']=root.findtext('LawBody/LawTitle');batch.append(out)
 return {'unitCount':len(batch),'characters':size,'rows':batch,'note':'Prepared sources are not reviewed. Read the complete source text; write individual reason and status in a separate reading-batch-review file.'}
if __name__=='__main__':
 z,plan,articles,pilot,reviewdir,out,n,chars=sys.argv[1:];done=reviewed(articles,pilot,reviewdir);r=prepare(zipfile.ZipFile(z),plan,done,int(n),int(chars));Path(out).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(len(done),r['unitCount'],r['characters'])
