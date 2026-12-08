"""Check explicit count-before-list claims against immediate XML list items."""
import collections,csv,io,json,re,sys,zipfile,importlib.util
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('r',Path(__file__).with_name('relative-refs.py'));r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
s=importlib.util.spec_from_file_location('n',Path(__file__).with_name('annex-refs.py'));n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
J=n.J
RX=re.compile(r'次の(['+J+r']+)(?:号|項目|事項|種類|つの(?:事項|要件|条件|算式))(?=に掲げる|に該当|の(?:いずれ|全て|すべて)|を|から|について|とする)')
def scan(root):
 body=root.find('LawBody')
 if body is None:return
 for si,scope in enumerate(body):
  if scope.tag not in ('MainProvision','SupplProvision'):continue
  for e,p,chain in r.walk(scope):
   parent=chain[-1]
   q=re.sub(r'\s+','', ''.join(e.itertext()))
   if '次の' not in q:continue
   if any(c in q for c in '「」『』') or any(x in q for x in ('改める','加える','削る','読み替え','読替え')):continue
   matches=list(RX.finditer(q))
   if len(matches)!=1:continue
   m=matches[0];expected=n.num(m[1])
   if not 1<=expected<=1000:continue
   if m[0].endswith('算式'):
    # The leading consecutive formula lists are the stated tests; later formulas in
    # definitions after an explanatory list are not separate tests.
    seq=[x for x in parent if x.tag=='List' and not r.excluded(x)]
    count=0
    for x in seq:
     if not any(a.tag=='ArithFormula' for a in x.iter()):break
     count+=1
    if count:
     yield {'scope':scope.tag,'scopeIndex':si,'path':p,'claim':m[0],'expected':expected,'actual':count,'quote':q,'basis':'leading formula-list entries'}
    continue
   tag='Item' if parent.tag=='Paragraph' else 'Subitem1' if parent.tag=='Item' else None
   if not tag:continue
   children=[x for x in parent if x.tag==tag and not r.excluded(x)]
   if not children:continue
   labels=[x.get('Num') for x in children]
   # Require simple consecutive labels to distinguish split/inserted provisions.
   if labels!=list(map(str,range(1,len(children)+1))):continue
   yield {'scope':scope.tag,'scopeIndex':si,'path':p,'claim':m[0],'expected':expected,'actual':len(children),'quote':q,'numberedChildren':labels}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for file in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',file)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,file)
 counter=collections.Counter();forms=collections.Counter();examples=[];mismatch=[]
 for lid,(d,v,file) in sorted(chosen.items()):
  root=E.fromstring(z.read(file),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for row in scan(root):
   row.update(law=lid,revision=d+'_'+v,title=root.findtext('LawBody/LawTitle'));same=row['expected']==row['actual'];counter['match' if same else 'mismatch']+=1;forms[(row['expected'],row['actual'])]+=1
   if not same:mismatch.append(row)
   elif len(examples)<15:examples.append(row)
 result={'laws':len(chosen),'asOf':day,'counts':counter,'forms':[[a,b,k] for (a,b),k in sorted(forms.items())],'examples':examples,'mismatches':mismatch}
 (out/'enumerated-counts.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counter)
if __name__=='__main__':main()
