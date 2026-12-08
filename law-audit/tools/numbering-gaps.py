"""Screen gaps in article and direct sibling numbering, preserving extracts and branch suffixes."""
import collections,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('i',Path(__file__).with_name('integrated-rule-inventory.py'));i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def gaps(labels):
 if not labels or any(not re.fullmatch(r'[1-9][0-9]*(?:_[1-9][0-9]*)*',x or '') for x in labels):return None
 base=sorted({int(n) for l in labels if '_' not in l for n in [l]});out=[];prev=0
 for n in base:
  if n>prev+1:out.append((prev+1,n-1))
  prev=n
 # A suffix with missing base is distinct from a deleted number range.
 orphan=sorted({l.split('_')[0] for l in labels if '_' in l and int(l.split('_')[0]) not in base},key=int)
 return out,orphan
def run(z,day):
 c=collections.Counter();examples=[];by=collections.Counter()
 for lid,(d,v,n) in sorted(i.choose(z,day).items()):
  root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));body=root.find('LawBody');title=''.join(body.find('LawTitle').itertext())
  for sc in body.xpath('MainProvision|SupplProvision'):
   groups=collections.defaultdict(list);extract=sc.get('Extract')=='true'
   for e in sc.iter(*i.TAGS):
    if excluded(e):continue
    key=(sc,e.tag) if e.tag=='Article' else (e.getparent(),e.tag)
    groups[key].append(e.get('Num'))
   for (parent,kind),labels in groups.items():
    c['groups']+=1
    result=gaps(labels)
    if result is None:c['unsupported-numbering']+=1;continue
    c['numeric-groups']+=1
    rs,orphans=result
    if not rs and not orphans:continue
    status='extract-gap' if extract else 'visible-gap-candidate'
    c[status]+=1;by[kind]+=1
    if status=='visible-gap-candidate' or len(examples)<100:
     examples.append(dict(law=lid,revision=d+'_'+v,title=title,scope=sc.tag,xmlPath=parent.getroottree().getpath(parent),kind=kind,status=status,missingRanges=rs,orphanBases=orphans,numbers=labels[:40]))
 return {'counts':c,'byKind':by,'examples':examples,'note':'Only positive integer/base and branch suffix forms. Extracts are separate; omitted or repealed numbering can be intentional. No error inferred from gap alone.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
