"""Rebuild private sourceText in saved metadata-only reading batches from frozen XML."""
import argparse,hashlib,json,re,zipfile
from pathlib import Path
from lxml import etree as E
def compact(e):return re.sub(r'\s+','',''.join(e.itertext()))
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def fingerprint(text):return hashlib.sha256(json.dumps(text,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def restore(z,source,output):
 b=json.loads(source.read_text());cache={}
 for row in b['rows']:
  a=row['representative'];key=a['law']+'_'+a['revision']
  if key not in cache:cache[key]=E.fromstring(z.read(key+'/'+key+'.xml'),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  loc=cache[key].xpath(a['xmlPath'])
  if len(loc)!=1:raise ValueError('nonunique source: '+row['unitId'])
  text=[compact(s) for s in loc[0].iter('Sentence') if not excluded(s) and (row['unitType']=='article-text-group' or not any(t.tag=='Article' for t in s.iterancestors()))]
  if fingerprint(text)!=row['sourceHash'] or sum(map(len,text))!=row['characters']:raise ValueError('source mismatch: '+row['unitId'])
  if 'sourceText'in row and row['sourceText']!=text:raise ValueError('stored source differs: '+row['unitId'])
  row['sourceText']=text
 if len(b['rows'])!=b['unitCount'] or sum(r['characters'] for r in b['rows'])!=b['characters']:raise ValueError('batch totals mismatch')
 output.write_text(json.dumps(b,ensure_ascii=False,indent=2))
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('metadata',type=Path);p.add_argument('destination',type=Path);a=p.parse_args()
 if a.metadata.resolve()==a.destination.resolve():p.error('destination must be separate from published records')
 a.destination.mkdir(parents=True,exist_ok=True)
 files=sorted(a.metadata.glob('reading-batch-[0-9][0-9][0-9][0-9].json'))
 if not files:p.error('no batch metadata')
 n=0
 with zipfile.ZipFile(a.archive) as z:
  for f in files:restore(z,f,a.destination/f.name);n+=json.loads(f.read_text())['unitCount']
 print(json.dumps({'batches':len(files),'sourceIdentitiesVerified':n}))
if __name__=='__main__':main()
