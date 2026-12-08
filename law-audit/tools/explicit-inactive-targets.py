"""Scan official XML for explicitly deleted target bodies (not an applicability assessment)."""
import collections,gzip,importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def load(n):
 s=importlib.util.spec_from_file_location(n,Path(__file__).with_name(n+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
i=load('integrated-rule-inventory');p=load('unified-reference-proofgen')
TAGS=i.TAGS
def excluded(e):return any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in (e,*e.iterancestors()))
def deleted(e):
 ss=[re.sub(r'\s+','',''.join(s.itertext())) for s in e.iter('Sentence') if not excluded(s)]
 return bool(ss) and all(s=='削除' for s in ss)
def run(z,day,ledger,out):
 refs=collections.defaultdict(set);counts=collections.Counter()
 for r in p.rows(ledger):
  for e in r['evidence']:
   if e['status'] not in ('exists','resolved','absent','absent-candidate'):continue
   if (k:=p.norm(e)) is not None:
    lid,si,path=k;refs[lid].add((si,path))
 chosen=i.choose(z,day)
 with gzip.open(out,'wt') as f:
  for lid,rs in sorted(refs.items()):
   if lid not in chosen:counts['missing-law']+=len(rs);continue
   d,v,n=chosen[lid];root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True));idx=collections.defaultdict(list)
   for si,scope in enumerate(root.find('LawBody')):
    if scope.tag not in ('MainProvision','SupplProvision'):continue
    for e in scope.iter(*TAGS):
     if excluded(e):continue
     path=tuple((x.tag,x.get('Num','')) for x in (*reversed(list(e.iterancestors())),e) if x.tag in TAGS)
     if (str(si),path) in rs:idx[(str(si),path)].append(e)
     if scope.tag=='MainProvision' and ('main',path) in rs:idx[('main',path)].append(e)
   for si,path in sorted(rs):
    found=idx[(si,path)];inactive=sum(deleted(e) for e in found)
    status='absent' if not found else 'duplicate' if len(found)>1 else 'explicit-deletion' if inactive else 'present-not-marked-deleted'
    counts[status]+=1
    f.write(json.dumps(dict(law=lid,revision=d+'_'+v,scope=si,path=path,presentCount=len(found),explicitDeletedCount=inactive,status=status),ensure_ascii=False,separators=(',',':'))+'\n')
 return {'counts':counts,'note':'Deletion means all visible Sentence nodes of the target contain exactly 削除; absence or explicit deletion is separate from legal applicability, historical editions or spent rules.'}
if __name__=='__main__':
 r=run(zipfile.ZipFile(sys.argv[1]),sys.argv[2],sys.argv[3],sys.argv[4]);Path(sys.argv[5]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r)
