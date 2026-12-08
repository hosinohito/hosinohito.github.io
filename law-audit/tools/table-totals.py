"""Check strict rectangular additive tables with a final explicit total row.
Different physical dimensions, mixed labels, grouped subtotals and merged cells are excluded.
"""
import collections,csv,io,json,re,sys,zipfile,importlib.util
from fractions import Fraction
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('n',Path(__file__).with_name('numeric-intervals.py'));n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
def cell(c):
 return re.sub(r'\s+','', ''.join(c.itertext()))
def scalar(q):
 q=q.translate(str.maketrans('０１２３４５６７８９，．－','0123456789,.-'))
 m=re.fullmatch(r'(-?(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?)(円|千円|万円|人|件|個|台|回|本|枚|組|か所|箇所)?',q)
 if m:return Fraction(m[1].replace(',','')),m[2] or ''
 m=re.fullmatch(r'([〇零一二三四五六七八九十百千万億、]+(?:[・点][〇零一二三四五六七八九]+)?)(円|千円|万円|人|件|個|台|回|本|枚|組|か所|箇所)?',q)
 if not m:return None
 try:return n.rational(m[1].replace('、','')),m[2] or ''
 except (ValueError,TypeError):return None
def grid(table):
 rows=table.findall('TableRow');occupied={};raw=[]
 for y,tr in enumerate(rows):
  x=0;row=[]
  for c in tr.findall('TableColumn'):
   if any(a.tag=='Table' for a in c.iter() if a is not c):return
   while (y,x) in occupied:x+=1
   try:h=int(c.get('rowspan','1'));w=int(c.get('colspan','1'))
   except ValueError:return
   if not 1<=h<=100 or not 1<=w<=100 or y+h>len(rows):return
   val=cell(c);row.append(val)
   for i in range(y,y+h):
    for j in range(x,x+w):
     if (i,j) in occupied:return
     occupied[(i,j)]=(val,y,x,h,w)
   x+=w
  raw.append(row)
 return raw,occupied
def scan(table):
 result=grid(table)
 if not result:return
 rows,gridmap=result
 if len(rows)<3:return
 last=rows[-1]
 if len([v for v in last if v in ('合計','計','総計')])!=1:return
 if any(any(v in ('合計','計','総計','小計','内数','内訳') for v in row) for row in rows[:-1]):return
 # Each numeric column must contain contiguous unmerged values, excluding only a prefix of headers.
 for i in sorted({x for y,x in gridmap if y==len(rows)-1}):
  total=gridmap[(len(rows)-1,i)]
  if total[4]!=1 or total[3]!=1:continue
  val=scalar(total[0])
  if val is None:continue
  values=[];start=None;valid=True
  for y in range(len(rows)-1):
   entry=gridmap.get((y,i));v=scalar(entry[0]) if entry and entry[3]==entry[4]==1 else None
   if v is None:
    if start is not None:valid=False;break
    continue
   if start is None:start=y
   if v[1]!=val[1]:valid=False;break
   values.append(v[0])
  if not valid or len(values)<2:continue
  # Exclude columns that include a subtotal label along data rows.
  if any(any(x in t for x in ('小計','内数','内訳','うち') for t in rows[y][:1]) for y in range(start,len(rows)-1)):continue
  total_calc=sum(values,Fraction(0));actual=val[0]
  yield {'column':i+1,'unit':val[1],'values':[[v.numerator,v.denominator] for v in values],'calculated':[total_calc.numerator,total_calc.denominator],'stated':[actual.numerator,actual.denominator],'equal':total_calc==actual,'rows':rows,'firstDataRow':start+1}
def main():
 z=zipfile.ZipFile(sys.argv[1]);day=sys.argv[2];out=Path(sys.argv[3]);rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for file in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',file)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,file)
 counts=collections.Counter();found=[];samples=[]
 for lid,(d,v,file) in sorted(chosen.items()):
  root=E.fromstring(z.read(file),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for table in root.iter('Table'):
   if any(n.r.excluded(x) for x in (table,*table.iterancestors())):continue
   counts['tables']+=1
   for row in scan(table):
    row.update(law=lid,revision=d+'_'+v,title=root.findtext('LawBody/LawTitle'),xmlPath=table.getroottree().getpath(table))
    counts['equal' if row['equal'] else 'different']+=1
    if not row['equal']:found.append(row)
    else:samples.append(row)
 result={'laws':len(chosen),'asOf':day,'counts':counts,'mismatches':found,'examples':samples}
 (out/'table-totals.json').write_text(json.dumps(result,ensure_ascii=False,indent=2));print(counts)
if __name__=='__main__':main()
