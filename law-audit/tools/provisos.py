"""Inventory XML-annotated provisos and determine their local main-text scope.
Run: python provisos.py laws.zip 20261208 output
No semantic interpretation of Japanese predicates is implied.
"""
import csv,collections,gzip,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def extract(root):
    body=root.find('LawBody')
    if body is None:return
    for si,scope in enumerate(body):
        if scope.tag not in ('MainProvision','SupplProvision'):continue
        for p in scope.iter():
            if p.tag not in ('ParagraphSentence','ItemSentence',*(f'Subitem{i}Sentence' for i in range(1,11))):continue
            anc=list(p.iterancestors())
            if any(x.tag in ('AmendProvision','QuoteStruct') or x.get('Delete')=='true' or x.get('Hide')=='true' for x in [p,*anc]):continue
            path=[(x.tag,x.get('Num')) for x in reversed(anc) if x.tag in ('Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11)))]
            if not path:continue
            sentences=[x for x in p if x.tag=='Sentence']
            preceding=[]
            for e in sentences:
                q=''.join(e.itertext())
                if e.get('Function')=='proviso':
                    mains=[(x.get('Num'),''.join(x.itertext())) for x in preceding]
                    # A sole explicit local main sentence establishes the XML grouping;
                    # multiple main sentences cannot be assigned an unambiguous target.
                    status='single' if len(mains)==1 else 'multiple' if mains else 'unlinked'
                    m=re.fullmatch(r'ただし、(.+?)(?:については|場合には|場合は|ときは|ときには)、この限りでない。',q)
                    yield dict(scope=scope.tag,scopeIndex=si,amendLaw=scope.get('AmendLawNum'),path=path,sentence=e.get('Num'),quote=q,main=mains,status=status,condition=m[1] if m else None)
                elif e.get('Function')=='main':preceding.append(e)
                else:preceding=[]
def run():
    z=zipfile.ZipFile(sys.argv[1]);today=sys.argv[2];out=Path(sys.argv[3])
    rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
    future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
    for n in z.namelist():
        m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
        if not m:continue
        lid,d,v=m.groups()
        if d<=today and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
    counts=collections.Counter();samples=collections.defaultdict(list);perlaw=collections.Counter()
    with gzip.open(out/'provisos.jsonl.gz','wt',encoding='utf8') as f:
        for lid,(d,v,n) in sorted(chosen.items()):
            root=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
            title=root.findtext('LawBody/LawTitle')
            for row in extract(root):
                row.update(law=lid,revision=d+'_'+v,title=title)
                key=row['status'];counts[key]+=1;perlaw[lid]+=1
                if row['condition'] is not None:counts['explicit_exclusion']+=1
                if len(samples[key])<5:samples[key].append(row)
                if row['condition'] and row['status']=='single' and len(samples['explicit_exclusion'])<5:samples['explicit_exclusion'].append(row)
                f.write(json.dumps(row,ensure_ascii=False)+'\n')
    result=dict(asOf=today,laws=len(chosen),affectedLaws=len(perlaw),counts=counts,samples=samples)
    (out/'provisos-summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(laws=len(chosen),affectedLaws=len(perlaw),counts=counts),ensure_ascii=False))
if __name__=='__main__':run()
