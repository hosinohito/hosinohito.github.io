"""Check exact law names in explicitly law-valued two-column tables.
Use official XML snapshot: python table-law-check.py laws.zip 20261208 output
Only scope supported: paragraph's own sentence explicitly says lower/right column contains laws.
"""
import csv,io,json,re,sys,zipfile,collections
from pathlib import Path
from lxml import etree as E
def norm(s):return re.sub(r'\s+','',s)
def plain(e):return norm(''.join(e.itertext()))
def check_cell(text,titles):
    text=norm(text)
    if text in titles:return 'known'
    # A parenthesized canonical law number is not part of the title.
    title=re.sub(r'（(?:明治|大正|昭和|平成|令和)[^（）]+?年法律第[^（）]+?号）$','',text)
    if title in titles:return 'known-numbered'
    for m in re.finditer(r'及び|並びに|又は|若しくは',text):
        if m.start() and m.end()<len(text) and all(check_cell(part,titles).startswith('known') for part in (text[:m.start()],text[m.end():])):return 'known-compound'
    if text.endswith(('法','法律')):return 'unknown-law-name'
    return 'not-law-name'
def scan(root,titles):
    for p in root.xpath('LawBody/MainProvision//Paragraph|LawBody/SupplProvision//Paragraph'):
        if any(e.tag in ('AmendProvision','QuoteStruct') or e.get('Delete')=='true' or e.get('Hide')=='true' for e in (p,*p.iterancestors())):continue
        s=p.find('ParagraphSentence')
        if s is None:continue
        sentence=plain(s)
        if not re.search(r'(?:同表|その表|次の表|表)の(?:下|右)欄に掲げる法律（これらに基づく命令を含む。）の定めるところによる',sentence):continue
        for t in p.xpath('./TableStruct/Table'):
            for row in t.findall('TableRow'):
                cells=row.findall('TableColumn')
                if len(cells)!=2:continue
                key,value=map(plain,cells)
                if not value or value in ("法律","法令"):continue
                a=p.getparent()
                yield {'article':a.get('Num') if a.tag=='Article' else None,'paragraph':p.get('Num'),'context':sentence,'left':key,'right':value,'status':check_cell(value,titles)}
def run():
    z=zipfile.ZipFile(sys.argv[1]);today=sys.argv[2];out=Path(sys.argv[3])
    rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))))
    future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
    for n in z.namelist():
        m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
        if not m:continue
        lid,d,v=m.groups()
        if d<=today and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
    titles={norm(r['法令名']) for r in rows if r['法令ID'] in chosen and r['本文URL'].rsplit('/',1)[-1]==chosen[r['法令ID']][0]+'_'+chosen[r['法令ID']][1]}
    def load(n):return E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
    if not titles:raise ValueError('Current law title index empty')
    results=[]
    for lid,(d,v,n) in chosen.items():
        root=load(n)
        for row in scan(root,titles):results.append(dict(row,law=lid,revision=d+'_'+v))
    counts=collections.Counter(r['status'] for r in results)
    # Actual 2021 reference-material correction, not hypothetical input.
    # Source: official Cabinet Office errata, PDF page 4, article 18 para 2.
    fixture={'source':'https://www.cao.go.jp/houan/pdf/204/204seigo_6.pdf#page=4','law':'411AC0000000089','article':'18','paragraph':'2','before':'国家戦略特別区域諮問会議','after':'国家戦略特別区域法','left':'国家戦略特別区域諮問会議'}
    fixture.update(beforeStatus=check_cell(fixture['before'],titles),afterStatus=check_cell(fixture['after'],titles))
    assert fixture['beforeStatus']=='not-law-name' and fixture['afterStatus']=='known'
    data={'asOf':today,'laws':len(chosen),'counts':counts,'rows':results,'historicalFixture':fixture}
    (out/'table-law-review.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'counts':counts,'historicalFixture':fixture},ensure_ascii=False))
if __name__=='__main__':run()
