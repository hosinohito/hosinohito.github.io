"""Resolve main-provision article gap candidates against all versions in the fixed archive."""
import collections,json,sys,zipfile
from pathlib import Path
from lxml import etree as E
def nums(z,file):
 root=E.fromstring(z.read(file),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));return {a.get('Num') for a in root.xpath('LawBody/MainProvision//Article[not(ancestor::AmendProvision) and not(ancestor::QuoteStruct)]') if a.get('Delete')!='true' and a.get('Hide')!='true'}
def run(z,data):
 c=collections.Counter();out=[]
 for r in data['examples']:
  if r['status']!='visible-gap-candidate' or r['scope']!='MainProvision' or r['kind']!='Article':continue
  missing={str(n) for a,b in r['missingRanges'] for n in range(a,b+1)}|set(r['orphanBases'])
  found=[]
  for f in z.namelist():
   if not(f.startswith(r['law']+'_') and f.endswith('.xml')):continue
   rev=f.split('/')[0].removeprefix(r['law']+'_');cover=missing&nums(z,f)
   if cover:found.append(dict(revision=rev,found=len(cover),all=len(cover)==len(missing)))
  status='appears-in-later-edition' if any(x['all'] and x['revision'][:8]>r['revision'][:8] for x in found) else 'unresolved'
  c[status]+=1;out.append({**r,'missingCount':len(missing),'editionEvidence':found,'review':status})
 return {'counts':c,'rows':out,'note':'Later edition supplies all omitted articles for staged-effective candidates; no interpretation of remaining gaps or enforcement.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),json.load(open(sys.argv[2])));Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
