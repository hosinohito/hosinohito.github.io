"""Tag citations that may depend on a historical revision; do not silently treat them as current."""
import collections,gzip,hashlib,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
HIST=re.compile(r'改正前|廃止前|従前の例|なお(?:その|従前の)?効力|旧(?:法|令|規則|省令|法律|政令|規定)')
def rows(p):
 with gzip.open(p,'rt') as f:
  for l in f:yield json.loads(l)
def compact(s):return re.sub(r'\s+','',s)
def evidence(q,start,end):
 window=q[max(0,start-160):end];near=sorted(set(m[0] for m in HIST.finditer(window)))
 other=sorted(set(m[0] for m in HIST.finditer(q)))
 if near:return 'near-preceding-marker',near
 if other:return 'other-marker-in-sentence',other
 return None,[]
def run(z,src,out):
 groups=collections.defaultdict(dict);c=collections.Counter()
 for r in rows(src):
  key=(r['sourceLaw'],r['sourceRevision']);sid=r['sourceId'];g=groups[key];g.setdefault(sid,[r['sourceXmlPath'],r['textHash'],[]]);g[sid][2].append((r['offset'],r['end']));c['reference-spans']+=1
 with gzip.open(out,'wt') as o:
  for (law,rev),g in sorted(groups.items()):
   k=law+'_'+rev;root=E.fromstring(z.read(k+'/'+k+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for sid,(xp,h,spans) in g.items():
    hits=root.xpath(xp)
    if len(hits)!=1:raise ValueError('ambiguous source')
    q=compact(''.join(hits[0].itertext()))
    if hashlib.sha256(q.encode()).hexdigest()!=h:raise ValueError('wrong source hash')
    c['unique-source-nodes']+=1
    if not HIST.search(q):continue
    for a,b in spans:
     status,marks=evidence(q,a,b)
     if status:
      c[status]+=1
      o.write(json.dumps(dict(sourceId=sid,offset=a,end=b,law=law,revision=rev,xmlPath=xp,markers=marks,status=status),ensure_ascii=False)+'\n')
 return {'counts':c,'note':'Conservative source-side historical-context tags, not target revision resolution. A present marker can be unrelated; absence of these markers does not establish present applicability.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3]);Path(sys.argv[4]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
