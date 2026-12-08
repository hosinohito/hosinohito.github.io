"""Compare manually transcribed numbering in MIC's final amendment PDF to e-Gov version JSON.
The PDF is the final ministry text published with the public-comment decision, not the gazette copy.
"""
import json,sys,unicodedata
from pathlib import Path
def walk(n):
 if not isinstance(n,dict):return
 yield n
 for c in n.get('children',[]):yield from walk(c)
def text(n):
 if isinstance(n,str):return n
 return ''.join(text(c) for c in n.get('children',[]))
def child(n,tag):
 return next((c for c in n.get('children',[]) if isinstance(c,dict) and c.get('tag')==tag),None)
def normalized(s): return ''.join(unicodedata.normalize('NFKC',s).split())
def items(j,scope):
 body=next(x for x in walk(j['law_full_text']) if x.get('tag')=='LawBody')
 if scope=='Article24':
  a=next(x for x in walk(body) if x.get('tag')=='Article' and x.get('attr',{}).get('Num')=='24')
  tag,label='Paragraph','ParagraphNum'
 else:
  a=next(x for x in body['children'] if isinstance(x,dict) and x.get('tag')=='AppdxTable' and text(child(x,'AppdxTableTitle'))==scope)
  tag,label='Item','ItemTitle'
 for x in a['children']:
  if isinstance(x,dict) and x.get('tag')==tag:
   yield {'num':x['attr'].get('Num'),'label':normalized(text(child(x,label))), 'body':normalized(text(x))}
# Source: https://public-comment.e-gov.go.jp/pcm/download?seqNo=0000319108, pp9,12,14.
# The anchors are identifiers selected to locate the two distinct bodies, not excerpts from the PDF.
CASES=[
 ('Article24',9,'八〇〇MHz帯広帯域小電力無線システム','第五十四条の三第五項','37','36','36'),
 ('別表第二号',12,'846.5MHz以上854.5MHz以下','第58条の2の13','第86','第85','第85'),
 ('別表第三号',14,'第54条の3第5項','総務大臣は、特に必要があると認めるときは','73','74','73'),
]
def extract(items_,anchor):
 matches=[{'num':q['num'],'label':q['label']} for q in items_ if anchor in q['body']]
 if len(matches)>1:raise ValueError('ambiguous body: '+anchor)
 return matches[0] if matches else None
def compare(before,after):
 results=[]
 for scope,page,anchor1,anchor2,expected1,expected2,_ in CASES:
  a=list(items(before,scope));b=list(items(after,scope))
  records=[]
  for anchor,expected in [(anchor1,expected1),(anchor2,expected2)]:
   old,new=extract(a,anchor),extract(b,anchor)
   if new is None:raise ValueError("missing body: "+anchor)
   records.append({'anchor':anchor,'before':old,'after':new,'expectedLabel':expected,'matches':new is not None and new['label']==expected})
  results.append({'scope':scope,'page':page,'records':records,'labelMismatchCount':sum(not x['matches'] for x in records)})
 return {'beforeRevision':before['revision_info']['law_revision_id'],'afterRevision':after['revision_info']['law_revision_id'],'ministryPDF':'https://public-comment.e-gov.go.jp/pcm/download?seqNo=0000319108','gazetteOriginalChecked':False,'results':results}
if __name__=='__main__':
 result=compare(json.load(open(sys.argv[1])),json.load(open(sys.argv[2])));Path(sys.argv[3]).write_text(json.dumps(result,ensure_ascii=False,indent=2))
 print([(r['scope'],r['labelMismatchCount']) for r in result['results']])
