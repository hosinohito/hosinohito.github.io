"""Link explicit previous/next provision exclusions to independently read XML siblings."""
import collections,gzip,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
RX=re.compile(r'^(前項|次項|前条|次条)(?:の|に規定する|に定める)場合(?:を除き|以外の場合(?:は|には|において))$')
def related(node,word):
 tag='Paragraph' if word.endswith('項') else 'Article'
 if tag=='Article' and node.tag!='Article':
  node=next((x for x in node.iterancestors() if x.tag=='Article'),None)
 if node is None or node.tag!=tag:return None
 sib=[x for x in node.getparent() if x.tag==tag]
 if node not in sib:return None
 i=sib.index(node)+(1 if word.startswith('次') else -1)
 return sib[i] if 0<=i<len(sib) and sib[i].get('Delete')!='true' and sib[i].get('Hide')!='true' else None
def locate(scope,path):
 if len(path)!=2 or path[0][0]!='Article' or path[1][0]!='Paragraph':return None
 a=scope.xpath('.//Article[@Num=$a]/Paragraph[@Num=$p]',a=path[0][1],p=path[1][1]);return a[0] if len(a)==1 else None
def scan(z,src):
 c=collections.Counter();hits=[];rootcache={}
 for line in gzip.open(src,'rt'):
  r=json.loads(line)
  for q in r['conditions']:
   m=RX.fullmatch(q)
   if not m:continue
   c['candidateOccurrences']+=1
   if r['scope']!='MainProvision':c['non-main']+=1;continue
   k=r['law']+'_'+r['revision']
   if k not in rootcache:rootcache[k]=E.fromstring(z.read(k+'/'+k+'.xml'))
   root=rootcache[k];scope=root.find('LawBody')[r['scopeIndex']]
   node=locate(scope,r['path'])
   if node is None:c['source-unresolved']+=1;continue
   dst=related(node,m[1])
   if dst is None:c['target-unresolved']+=1;continue
   c['target-linked']+=1
   # retain only a non-sensitive, illustrative verified source record in public output
   if r['law']=='331M50000800044' and r['path']==[['Article','50'],['Paragraph','7']]:
    p=dst.find('ParagraphSentence/Sentence');text=re.sub(r'\s+','',''.join(p.itertext()))
    if not text.endswith('回送板を掲出しなければならない。'):raise ValueError('unexpected target rule')
    hits.append({'law':r['law'],'revision':r['revision'],'sourcePath':r['path'],'targetParagraph':dst.get('Num'),'relation':'complement','sourceVerified':True})
 return {'counts':c,'verifiedExamples':hits}
if __name__=='__main__':
 r=scan(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
