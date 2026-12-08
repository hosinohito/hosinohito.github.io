"""Retain visible non-Article sentences in main/supplementary scopes, e.g. unnumbered annex paragraphs."""
import collections,gzip,hashlib,importlib.util,json,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('a',Path(__file__).with_name('article-rule-ledger.py'));a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def run(z,day,inv,edges,out):
 target={r['sourceId']:r for r in a.rows(inv) if not any(t=='Article' for t,n in r['path'])};deps={r['to'] for r in a.rows(edges)};seen=set();c=collections.Counter()
 with gzip.open(out,'wt') as f:
  for lid,(d,v,n) in sorted(a.i.choose(z,day).items()):
   rev=d+'_'+v;root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody')
   for si,sc in enumerate(body):
    if sc.tag not in ('MainProvision','SupplProvision'):continue
    for e in sc.xpath('.//Sentence[not(ancestor::Article)]'):
     if a.excluded(e):continue
     q=a.i.compact(''.join(e.itertext()));xp=e.getroottree().getpath(e);sid=a.sha(lid+'|'+rev+'|'+xp);h=a.sha(q)
     c['nonarticle-visible-sentences']+=1
     r=target.get(sid)
     row=dict(sourceId=sid,law=lid,revision=rev,scopeIndex=si,xmlPath=xp,textHash=h,quote=q,reviewStatus='unclassified')
     if r:
      assert h==r['textHash'];seen.add(sid);row.update(ruleTypes=a.types(r['components']),components=r['components'],reviewStatus='machine-candidate');c['machine-candidate']+=1
     elif sid in deps:row['reviewStatus']='structural-dependency';c['structural-dependency']+=1
     else:c['unclassified']+=1
     f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
 assert len(seen)==len(target)
 return {'counts':c,'note':'Every visible sentence with no Article ancestor is retained. Unclassified does not mean no legal rule.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),*sys.argv[2:6]);Path(sys.argv[6]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
