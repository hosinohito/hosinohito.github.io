# Run from law-audit/ after audit.py: python tools/semantic-scan.py /path/to/all_law.zip
import json,zipfile,re,collections,sys
from lxml import etree as E
from pathlib import Path
data=json.load(open('law-audit.json'))
z=zipfile.ZipFile(sys.argv[1])
kan='〇零一二三四五六七八九十百千万０１２３４５６７８９0-9'
def num(x):
 x=x.translate(str.maketrans('０１２３４５６７８９','0123456789'));ds={c:i for i,c in enumerate('〇一二三四五六七八九')};ds['零']=0
 if x.isdigit():return int(x)
 if x and all(c in ds for c in x):return int(''.join(str(ds[c]) for c in x))
 v=0;n=0
 for c in x:
  if c in ds:v=ds[c]
  elif c in '十百千':n+=(v or 1)*{'十':10,'百':100,'千':1000}[c];v=0
  else:return None
 return n+v
def txt(e):return ''.join(e.itertext()).strip() if e is not None else ''
count_rx=re.compile(r'(?:次の|次に掲げる|以下の)(['+kan+r']+)(?:の)?(個|種類|区分|事項|要件|条件|方法|場合|項目|段階|号)(?:の|に|を|と|、|。|が|から|で|$)')
interval_rx=re.compile(r'(['+kan+r']+(?:[・．.点]['+kan+r']+)?)(円|万円|人|日|年|月|時間|分|秒|パーセント|％|メートル|キロメートル|平方メートル|グラム|キログラム|歳)(以上|を超え)(?:であつて|であって|かつ|、|及び|又は|又ハ)?(['+kan+r']+(?:[・．.点]['+kan+r']+)?)(円|万円|人|日|年|月|時間|分|秒|パーセント|％|メートル|キロメートル|平方メートル|グラム|キログラム|歳)(以下|未満)')
definition_rx=re.compile(r'「([^」]{1,40})」とは、([^。]{1,500}?)をいう。')
out={'modalities':[],'count':[],'interval':[],'definitions':[],'defCount':0,'rangeCount':0,'listCount':0,'articles':0}
for lid,l in data['laws'].items():
 p=f"{lid}_{l['date']}_{l['rev']}";name=f"{p}/{p}.xml"
 root=E.fromstring(z.read(name),parser=E.XMLParser(no_network=True,resolve_entities=False,huge_tree=True))
 main=root.find('.//MainProvision')
 if main is None:continue
 for a in main.xpath('.//Article[not(ancestor::AmendProvision) and not(ancestor::QuoteStruct)]'):
  if a.get('Delete')=='true' or a.get('Hide')=='true':continue
  k=a.get('Num','');out['articles']+=1
  for par in a.findall('Paragraph'):
   pno=par.get('Num','1')
   h=txt(par.find('ParagraphSentence'));items=[i for i in par.findall('Item') if i.get('Delete')!='true' and i.get('Hide')!='true']
   if items and re.search(r'この(?:法律|政令|省令|府令|規則)において.{0,120}(?:用語|意義|定義)',h):
    for item in items:
     t=txt(item.find('ItemSentence'))
     m=re.match(r'([^　\s。]{1,50})[　\s]+(.{1,1000}?)をいう。',t)
     if m:
      out['defCount']+=1;out['definitions'].append([lid,k,pno,m[1].strip('「」'),m[2]])
   if items:
    for m in count_rx.finditer(h):
     expected=num(m[1]); actual=len(items)
     if expected is None:continue
     out['listCount']+=1
     out.setdefault('lists',[]).append([lid,k,pno,expected,actual,h[:350],[txt(i.find('ItemTitle')) for i in items[:30]]])
     if expected!=actual:out['count'].append([lid,k,pno,expected,actual,h[:350],[txt(i.find('ItemTitle')) for i in items[:30]]])
   for se in par.xpath('.//Sentence[not(ancestor::AmendProvision) and not(ancestor::QuoteStruct)]'):
    t=txt(se)
    for suffix,kind in [('しなければならない。','must'),('してはならない。','forbidden'),('しなければならない','must'),('してはならない','forbidden')]:
     if t.endswith(suffix):
      prefix=t[:-len(suffix)].strip()
      if len(prefix)>=5:out['modalities'].append([lid,k,pno,kind,prefix])
      break
    for m in interval_rx.finditer(t):
     if m[2]!=m[5] or '又' in m[0]:continue
     lo=num(m[1]);hi=num(m[4])
     if lo is None or hi is None:continue
     out['rangeCount']+=1
     out.setdefault('ranges',[]).append([lid,k,pno,lo,hi,m[2],m[3],m[6],t[max(0,m.start()-60):m.end()+40]])
     if lo>hi or (lo==hi and (m[3]=='を超え' or m[6]=='未満')):out['interval'].append([lid,k,pno,lo,hi,m[2],m[3],m[6],t[max(0,m.start()-60):m.end()+40]])
    for m in definition_rx.finditer(t):
     out['defCount']+=1
     out['definitions'].append([lid,k,pno,m[1],m[2]])
open('semantic-scan.json','w').write(json.dumps(out,ensure_ascii=False))
print({k:len(v) if isinstance(v,list) else v for k,v in out.items()})
for cat in ['count','interval']:
 print(cat)
 for row in out[cat][:20]:print(data['laws'][row[0]]['title'],row[1:])
