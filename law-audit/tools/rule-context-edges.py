"""Structural dependency edges from source rules to direct child condition sentences and provisos."""
import collections,csv,gzip,hashlib,importlib.util,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('i',Path(__file__).with_name('integrated-rule-inventory.py'));i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
MARK=re.compile(r'次(?:の各号|に掲げる|のいずれか)|第[一二三四五六七八九十百]+号から第[一二三四五六七八九十百]+号まで')
def sid(lid,rev,s):return hashlib.sha256((lid+'|'+rev+'|'+s.getroottree().getpath(s)).encode()).hexdigest()
def excluded(s):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (s,*s.iterancestors()))
def directly(node):
 container=node.find(node.tag+'Sentence')
 if container is None:return []
 return [s for s in container.iter('Sentence') if not excluded(s)]
def run(z,day,inventory,dst,provenance):
 labeled={json.loads(l)['sourceId'] for l in gzip.open(inventory,'rt')};deps=set();c=collections.Counter();examples=[];seen=set();targets={r['sourceId'] for r in json.load(open(provenance))['rows']}
 with gzip.open(dst,'wt') as out:
  for lid,(d,v,name) in sorted(i.choose(z,day).items()):
   rev=d+'_'+v;root=E.fromstring(z.read(name),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
   for scope in root.xpath('LawBody/MainProvision|LawBody/SupplProvision'):
    for node in scope.iter(*i.TAGS):
     if node.tag=='Article' or excluded(node):continue
     sentences=directly(node)
     if not sentences:continue
     edges=[]
     # Item descendants are not flattened: only direct child rule/condition locations.
     children=[x for x in node if x.tag in i.TAGS and x.tag!='Article' and not excluded(x)]
     if children:
      heads=[x for x in sentences if MARK.search(i.compact(''.join(x.itertext())))]
      for head in heads:
       for child in children:
        for target in directly(child):edges.append((head,target,'direct-list-child'))
     mains=[s for s in sentences if s.get('Function')!='proviso' and not i.compact(''.join(s.itertext())).startswith(('ただし','但し'))]
     prov=[s for s in sentences if s.get('Function')=='proviso' or i.compact(''.join(s.itertext())).startswith(('ただし','但し'))]
     # One unambiguous principal sentence only; otherwise record unresolved group count.
     if prov and len(mains)!=1:c['ambiguous-proviso-groups']+=1
     if len(mains)==1:
      for p in prov:edges.append((mains[0],p,'proviso-sibling'))
     for head,target,kind in edges:
      a,b=sid(lid,rev,head),sid(lid,rev,target)
      if a not in labeled:continue
      key=(a,b,kind)
      if key in seen:continue
      seen.add(key);deps.add(b);c[kind]+=1
      row={'law':lid,'revision':rev,'from':a,'to':b,'kind':kind,'targetLabeled':b in labeled}
      out.write(json.dumps(row,separators=(',',':'))+'\n')
      if lid=='334AC0000000141' and len(examples)<20 and b in targets:examples.append(row)
 c['unique-dependencies']=len(deps);c['unlabeled-dependencies']=len(deps-labeled);c['reviewed-source-dependencies']=len(deps&targets)
 c['reviewed-source-covered-by-surface-or-dependency']=len((deps|labeled)&targets)
 return {'counts':c,'pensionExamples':examples,'note':'Edges reflect direct XML structure and explicit list markers, not Boolean semantics or complete cross-reference resolution.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3],sys.argv[4],sys.argv[5]);Path(sys.argv[6]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
