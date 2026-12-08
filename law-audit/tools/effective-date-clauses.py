"""Extract the default and explicitly enumerated effective-date branches.
Unknown/incomplete items stay unresolved; do not reconstruct omitted statutory material.
"""
import collections,csv,io,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
N='[元〇零一二三四五六七八九十百０-９0-9]+'
DATE=r'(?:明治|大正|昭和|平成|令和)'+N+'年'+N+'月'+N+'日'
ABS=re.compile('^'+DATE+'$')
DEFAULT=re.compile(r'^この(?:法律|政令|省令|府令|規則|命令|勅令)(?:（[^（）]+）)?は、?(.+?)から施行する。?$')
BEFORE=re.compile(r'(.{1,220}?の施行の日)が(.{1,220}?の施行の日前)である場合(?:（([^（）]+)）)?には、?')
REPLACE=re.compile(r'^([^「」]{1,160})中「([^「」]+)」とあるのは、?「([^「」]+)」と(?:する。|し、|する、)')
def t(n):return ''.join(''.join(n.itertext()).split()) if n is not None else ''
def date_kind(q):
 if ABS.fullmatch(q):return 'absolute'
 if q=='公布の日':return 'promulgation'
 if '政令で定める日' in q or '省令で定める日' in q:return 'delegated'
 if '施行の日' in q:return 'other-event'
 if '公布の日から起算して' in q:return 'relative'
 return 'unknown'
def effective(a):
 out=[]
 for p in a.findall('Paragraph'):
  for s in p.xpath('./ParagraphSentence/Sentence'):
   q=t(s);m=DEFAULT.fullmatch(q)
   if m:out.append({'branch':'default','dateExpression':m[1],'kind':date_kind(m[1]),'paragraph':p.get('Num')})
  for it in p.findall('Item'):
   s=it.find('ItemSentence');cols=s.findall('Column') if s is not None else []
   if len(cols)==2:
    target,expr=map(t,cols);out.append({'branch':'exception','paragraph':p.get('Num'),'item':it.get('Num'),'selector':target,'dateExpression':expr,'kind':date_kind(expr)})
   else:
    out.append({'branch':'exception','paragraph':p.get('Num'),'item':it.get('Num'),'selector':t(s),'dateExpression':None,'kind':'unknown'})
 return out
def coordination(a):
 for s in a.iter('Sentence'):
  q=t(s)
  for m in BEFORE.finditer(q):
   row={'condition':'strict-before','priorEventText':m[1],'laterEventText':m[2].removesuffix('前'),'conditionExclusion':m[3],'source':q}
   x=REPLACE.match(q[m.end():])
   if x:row['replacement']={'selector':x[1],'old':x[2],'new':x[3]}
   yield row
def scan(z,day):
 rows=list(csv.DictReader(io.StringIO(z.read('all_law_list.csv').decode('utf-8-sig'))));future={(r['法令ID'],r['本文URL'].rsplit('/',1)[-1]) for r in rows if r.get('未施行')};chosen={}
 for n in z.namelist():
  m=re.match(r'([^/]+)_(\d{8})_([^/]+)/.*\.xml$',n)
  if m:
   lid,d,v=m.groups()
   if d<=day and (lid,d+'_'+v) not in future and (lid not in chosen or (d,v)>chosen[lid][:2]):chosen[lid]=(d,v,n)
 seen=set();c=collections.Counter();examples=[];coords=[];formset=set();flags=[]
 for lid,(d,v,n) in sorted(chosen.items()):
  r=E.fromstring(z.read(n),parser=E.XMLParser(resolve_entities=False,no_network=True,huge_tree=True))
  for sc in r.xpath('LawBody/SupplProvision'):
   for a in sc.findall('Article'):
    cap=t(a.find('ArticleCaption'))
    if '施行期日' not in cap and '調整規定' not in cap:continue
    k=(sc.get('AmendLawNum') or lid,a.get('Num'),t(a))
    if k in seen:continue
    seen.add(k)
    if '施行期日' in cap:
     c['effectiveArticles']+=1;rs=effective(a);c['effectiveWithBranches']+=bool(rs)
     if not rs:c['unparsedArticles']+=1
     for x in rs:c[x['branch']+'-'+x['kind']]+=1
     if len({x['dateExpression'] for x in rs if x['kind']!='unknown'})>1:
      c['multipleDateExpressions']+=1
      if len(examples)<10:examples.append({'sourceLaw':lid,'revision':d+'_'+v,'amendLawNum':sc.get('AmendLawNum'),'article':a.get('Num'),'branches':[{'branch':x['branch'],'item':x.get('item'),'kind':x['kind'],'dateExpression':x['dateExpression']} for x in rs]})
    if '調整規定' in cap:
     c['coordinationArticles']+=1
     for x in coordination(a):
      c['strictBeforeConditions']+=1;c['strictBeforeWithReplacement']+=bool(x.get('replacement'))
      if len(coords)<20:
       coords.append({'sourceLaw':lid,'revision':d+'_'+v,'amendLawNum':sc.get('AmendLawNum'),'article':a.get('Num'),'condition':x['condition']})
 return {'asOf':day,'laws':len(chosen),'counts':c,'examples':examples,'coordinationExamples':coords}
if __name__=='__main__':
 res=scan(zipfile.ZipFile(sys.argv[1]),sys.argv[2]);Path(sys.argv[3]).write_text(json.dumps(res,ensure_ascii=False,indent=2));print(res['counts'])
