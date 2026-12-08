"""Source review of general and chapter-local meaning in a financial regulation.
A narrower definition can override a general one; this model is not a legal determination.
"""
import json,zipfile,re,sys
from pathlib import Path
from lxml import etree as E
def run(z,src):
 r=next(x for x in json.load(open(src))['results'] if x['law']=='419M60000002052' and x['status']=='scope-unresolved')
 lid=r['law'];rev=r['revision'];k=lid+'_'+rev;root=E.fromstring(z.read(k+'/'+k+'.xml'));body=root.find('LawBody/MainProvision')
 entries=[]
 for path in r['positions']:
  a,p,i=[x[1] for x in path];node=body.xpath('.//Article[@Num=$a]/Paragraph[@Num=$p]/Item[@Num=$i]',a=a,p=p,i=i)
  if len(node)!=1:raise ValueError('ambiguous source')
  x=node[0];scope=re.sub(r'\s+','',''.join(x.getparent().find('ParagraphSentence').itertext()));term=''.join(x.find('ItemSentence/Column[@Num="1"]').itertext()).strip();meaning=''.join(x.find('ItemSentence/Column[@Num="2"]').itertext()).strip()
  if term!='役員':raise ValueError('term mismatch')
  entries.append({'path':path,'scope':scope,'meaning':meaning})
 if not entries[0]['scope'].startswith('この府令（第十六号') or not entries[1]['scope'].startswith('この章（'):raise ValueError('scope mismatch')
 lid2='323AC0000000025';rev2='20261130_505AC0000000079';k=lid2+'_'+rev2;target=E.fromstring(z.read(k+'/'+k+'.xml'))
 refs=[]
 for a,p,i in [('21','1','1'),('66_28','1','2')]:
  x=target.xpath('LawBody/MainProvision//Article[@Num=$a]/Paragraph[@Num=$p]/Item[@Num=$i]',a=a,p=p,i=i)
  if len(x)!=1:raise ValueError('reference missing')
  refs.append({'law':lid2,'revision':rev2,'path':[a,p,i],'exists':True})
 return {'law':lid,'revision':rev,'entries':entries,'targetReferences':refs,'verdict':'overlapping-general-and-explicit-chapter-local-definition','note':'Both references exist; different declared scope and chapter-specific definition. A narrower-definition precedence interpretation is plausible; no confirmed contradiction. Chapter exclusions are not evaluated exhaustively.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['verdict'])
