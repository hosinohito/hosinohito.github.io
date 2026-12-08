"""Resolve sentence-leading relative references in XML provision hierarchies.
Restrict to literal main/supplementary contexts. No guessing '同' or embedded targets.
Usage: python relative-refs.py laws.zip YYYYMMDD output
"""
import collections,csv,gzip,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
TAGS={'Article','Paragraph','Item',*(f'Subitem{i}' for i in range(1,11))}
REL=re.compile(r'^(前|次)(条|項|号)(?![のノ]?[一二三四五六七八九十百]+)')
KIND={'条':'Article','項':'Paragraph','号':'Item'}
def excluded(e):
    return e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true'
def walk(e,path=(),chain=()):
    if excluded(e):return
    if e.tag in TAGS:
        if e.get('Num') is None:return
        path=path+((e.tag,e.get('Num')),);chain=chain+(e,)
    if e.tag=='Sentence' and path and e.getparent().tag in {'ParagraphSentence','ItemSentence',*(f'Subitem{i}Sentence' for i in range(1,11))}:yield e,path,chain
    for c in e:yield from walk(c,path,chain)
def relative(e,chain,scope):
    q=re.sub(r'\s+','', ''.join(e.itertext()))
    m=REL.match(q)
    if not m:return
    kind=KIND[m[2]]
    if kind=='Item' and any(a.tag.startswith('Subitem') for a in chain):return q,m,None,'nested-context'
    src=next((a for a in reversed(chain) if a.tag==kind),None)
    if src is None:return q,m,None,'source-level-missing'
    # Articles are legal sequence across Chapters/Sections; paragraphs/items use actual siblings.
    if kind=='Article':
        candidates=[a for a in scope.iter('Article') if not any(excluded(x) for x in (a,*a.iterancestors()))]
    else:
        candidates=[a for a in src.getparent() if a.tag==kind and not excluded(a)]
    if src not in candidates:return q,m,None,'source-not-found'
    i=candidates.index(src)+(-1 if m[1]=='前' else 1)
    if not 0<=i<len(candidates):return q,m,None,'boundary'
    target=candidates[i]
    targetpath=tuple((a.tag,a.get('Num')) for a in [*reversed(list(target.iterancestors())),target] if a.tag in TAGS)
    if any(x[1] is None for x in targetpath):return q,m,None,'target-unidentified'
    # Duplicate paths do not determine a unique target.
    if sum(1 for c in candidates if c.get('Num')==target.get('Num'))!=1:return q,m,targetpath,'ambiguous'
    return q,m,targetpath,'resolved'
def scan(root):
    body=root.find('LawBody')
    if body is None:return
    for si,scope in enumerate(body):
        if scope.tag not in ('MainProvision','SupplProvision'):continue
        for e,path,chain in walk(scope):
            r=relative(e,chain,scope)
            if not r:continue
            q,m,target,status=r
            yield {'scope':scope.tag,'scopeIndex':si,'amendLawNum':scope.get('AmendLawNum'),'path':path,'sentence':e.get('Num'),'quote':q,'reference':m[0],'target':target,'status':status}
def run():
    z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3])
    rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
    future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
    for n in z.namelist():
        m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
        if not m:continue
        lid,d,v=m.groups()
        if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
    counts=collections.Counter();examples=collections.defaultdict(list)
    with gzip.open(out/'relative-refs.jsonl.gz','wt',encoding='utf8') as f:
        for lid,(d,v,n) in sorted(chosen.items()):
            r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
            for row in scan(r):
                row.update(law=lid,revision=d+'_'+v,title=r.findtext('LawBody/LawTitle'))
                key=row['reference']+'_'+row['status'];counts[key]+=1
                if len(examples[key])<8:examples[key].append(row)
                f.write(json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n')
    result={'asOf':day,'laws':len(chosen),'counts':counts,'examples':examples}
    (out/'relative-refs-summary.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    print(json.dumps(counts,ensure_ascii=False))
if __name__=='__main__':run()
