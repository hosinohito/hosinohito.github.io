"""Connect parsed strict-before conditions to concrete dates, retaining unknowns.
Actual case: title changes only, not entire amendment text.
"""
import importlib.util,json,re,sys,zipfile
from pathlib import Path
from lxml import etree as E
def load(name):
 s=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'));m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
m=load('effective-date-clauses');d=load('prelaw-deadlines');ex=load('verify-effective-example');schedule=load('amendment-schedule')
def condition(row,aliases,dates,prior=None):
 a=aliases.get(row['priorEventText']);b=aliases.get(row['laterEventText'])
 if a not in dates or b not in dates:return None
 if dates[a]>=dates[b]:return False
 x=row.get('conditionExclusion')
 if x:
  if x!='前項に規定する場合を除く。' or prior is None:return None
  if prior:return False
 return True
def select(z,lid):
 n=max(n for n in z.namelist() if n.startswith(lid+'_') and n.endswith('.xml') and n.split('_')[1]<='20261208')
 return n,E.fromstring(z.read(n))
def delegated_dates(z):
 result={};evidence=[]
 for lid, amendments in [('361CO0000000095',{'平成二四年八月一〇日政令第二一一号':'A'}),('403CO0000000335',{'平成二四年一〇月一七日政令第二五八号':'B1','平成二四年一〇月一九日政令第二六一号':'B2'})]:
  n,r=select(z,lid)
  for sc in r.xpath('LawBody/SupplProvision'):
   key=amendments.get(sc.get('AmendLawNum'))
   if not key:continue
   q=m.t(sc);match=re.search(r'施行の日（('+m.DATE+r')）から施行する。',q)
   if not match:raise ValueError('missing delegated date: '+key)
   day=d.date(match[1]);assert day
   result[key]=str(day);evidence.append({'event':key,'law':lid,'revision':n.split('/')[0],'amendLawNum':sc.get('AmendLawNum'),'date':str(day)})
 return result,evidence
def model(row1,row2,aliases,dates):
 c1=condition(row1,aliases,dates);c2=condition(row2,aliases,dates,c1)
 if c1 is None or c2 is None:return {'status':'unresolved','conditions':[c1,c2]}
 old,new=ex.OLD,ex.NEW
 initial={'L':{'title':old,'text':'甲乙'}}
 events={'A':[schedule.Op('L','title',old,new)],'B1':[schedule.Op('L','text','甲','丙',old)],'B2':[schedule.Op('L','text','乙','丁',old)]}
 adjustments=[]
 for active,row,targets in [(c1,row1,['B1','B2']),(c2,row2,['B2'])]:
  if active:
   assert row['replacement']['old']==old and row['replacement']['new']==new
   for target in targets:adjustments.append((target,schedule.Adjustment('A',0,'expected_title',old,new)))
 a=schedule.audit(initial,events,adjustments,dates,precedence=[('B1','B2')])
 no=schedule.audit(initial,events,[],dates,precedence=[('B1','B2')])
 return {'conditions':[c1,c2],'adjustedTargets':[t for t,_ in adjustments],'result':a['status'],'withoutCoordination':no['status'],'endStates':a['distinctSuccessfulStates'],'orders':[r['order'] for r in a['results']]}
def actual(z):
 original=ex.main(z);n,r=select(z,'403AC0000000077');sc=next(s for s in r.xpath('LawBody/SupplProvision') if '法律第五三号' in (s.get('AmendLawNum') or ''))
 row1=next(m.coordination(sc.find('Article[@Num="31"]')));row2=original['paragraph2']
 aliases={row1['priorEventText']:'A',row1['laterEventText']:'B1',row2['priorEventText']:'A',row2['laterEventText']:'B2'}
 dates,evidence=delegated_dates(z);assert set(dates)=={'A','B1','B2'}
 result=model(row1,row2,aliases,dates);assert result['conditions']==[True,False] and result['result']=='all-pass' and result['withoutCoordination']=='all-fail'
 return {'actualDates':dates,'dateEvidence':evidence,'actualOrder':result,'counterfactualMiddle':model(row1,row2,aliases,{'A':'2012-12-01','B1':dates['B1'],'B2':dates['B2']}),'counterfactualLate':model(row1,row2,aliases,{'A':'2013-02-01','B1':dates['B1'],'B2':dates['B2']}),'scope':'題名参照の条件枝のみ。甲乙→丙丁は異なる改正箇所を示す合成アンカーであり、改正法全文の再現ではない。'}
if __name__=='__main__':
 x=actual(zipfile.ZipFile(sys.argv[1]));Path(sys.argv[2]).write_text(json.dumps(x,ensure_ascii=False,indent=2));print(x['actualOrder'])
