"""Recognize explicit temporal branches in an article with child numbered event conditions.
Retains literal selector and time expression instead of extrapolating statutory meaning.
"""
import json,re,sys,importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('n',Path(__file__).with_name('norm-v2.py'));n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
J='一二三四五六七八九十百千〇零'
BRANCH=re.compile(r'(?P<selector>.+?)については(?P<event>.+?)に該当するに至[つっ]た日(?P<offset>の翌日)?に$')
def branches(source):
 q=source.strip().removesuffix('。');parts,balanced=n.split_top(q)
 if not balanced:return None
 result=[]
 for p in parts[:-1]:
  x=BRANCH.fullmatch(p)
  if x:result.append({'selector':x['selector'],'eventReference':x['event'],'dayOffset':1 if x['offset'] else 0})
 return result if result and parts[-1].startswith('それぞれ') else None
def loss(source):
 q=source.strip().removesuffix('。');m=re.search(r'次の各号のいずれかに該当するに至[つっ]た日の翌日（(.+)は、その日）に、(.+)$',q)
 if not m:return None
 return {'defaultOffset':1,'sameDayException':m[1],'exceptionOffset':0,'effect':m[2]}
def run(src):
 data=json.load(open(src));rows=data['records'];a8=next(x for x in rows if x['path']==[['Article','8'],['Paragraph','1']]);a9=next(x for x in rows if x['path']==[['Article','9'],['Paragraph','1']])
 b=branches(a8['quote']);l=loss(a9['quote']);assert b and len(b)==3 and l
 def child(a):return [x['path'][-1][1] for x in rows if x['article']==a and x['path'][-1][0]=='Item']
 assert child('8')==['1','2','3','4','5'] and child('9')==['1','2','3','4','5','6']
 return {'sourceRevision':data['revision'],'article8':{'branches':b,'childEvents':child('8'),'selectorScope':'Article 7 eligibility reference retained literally'},'article9':{'timing':l,'childEvents':child('9')},'note':'Structural typed extraction of time branches; same-day exception content requires separate legal interpretation.'}
if __name__=='__main__':
 r=run(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['article8'],r['article9'])
