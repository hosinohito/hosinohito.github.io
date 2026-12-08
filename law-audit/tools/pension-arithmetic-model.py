"""Independent arithmetic and month-boundary audit; not a personal benefit calculator.
Exact rational arithmetic, explicit rounding stages and bounded abstract histories.
"""
from fractions import Fraction
import itertools,json,sys,zipfile,re
from pathlib import Path
from lxml import etree as E
def round_unit(x,u):
 x=Fraction(x,u);return int((x+Fraction(1,2))//1)*u
def weighted(paid,quarter,half,threequarter,full):
 # Under the explicitly restricted total <=480 domain all interim limits are nonnegative.
 if min(paid,quarter,half,threequarter,full)<0 or sum((paid,quarter,half,threequarter,full))>480:raise ValueError('outside ordinary domain')
 return Fraction(paid)+Fraction(7,8)*quarter+Fraction(3,4)*half+Fraction(5,8)*threequarter+Fraction(1,2)*full
def source_amount(base,ratio):
 return round_unit(Fraction(round_unit(base,100))*ratio,1)
def simplified_amount(base,ratio):
 return round_unit(Fraction(base)*ratio,100)
def rounding_compare():
 c={'worlds':0,'differences':0,'maxDifferenceYen':0}
 for base in range(780850,780951,10):
  for months in range(120,481):
   ratio=Fraction(months,480);a=source_amount(base,ratio);b=simplified_amount(base,ratio);c['worlds']+=1
   if a!=b:c['differences']+=1;c['maxDifferenceYen']=max(c['maxDifferenceYen'],abs(a-b))
 # Source example with already rounded standard amount from JPS brochure.
 ratio=weighted(400,40,0,0,40)/480
 return {'counts':c,'officialExample':{'sourceAmount':source_amount(847300,ratio),'referenceAmount':803170,'simplifiedRounding':simplified_amount(847300,ratio)},'note':'Synthetic standard amounts and contribution counts; old transition rules and special additions excluded.'}
def episodes(history):
 out=[];start=None
 for d,k in enumerate(history):
  if k and start is None:start=d
  if not k and start is not None:out.append((start,d));start=None
 if start is not None:out.append((start,len(history)))
 return out
def month_set(intervals,dpm):
 result=set()
 for a,b in intervals:
  x,y=a//dpm,b//dpm
  if x==y:result.add(x)
  else:result.update(range(x,y))
 return result
def direct_months(history,dpm):
 # Separate day-level definition, never calls episode extraction.
 out=set();n=len(history)
 for m in range((n+dpm-1)//dpm):
  lo=m*dpm;hi=min(n,(m+1)*dpm)
  if hi-lo!=dpm:continue
  if history[hi-1]:out.add(m);continue
  entered=False
  for d in range(lo,hi):
   previous=history[d-1] if d else 0
   if history[d] and not previous:entered=True
   if not history[d] and previous and entered:out.add(m)
 return out
def compare_periods():
 c={'worlds':0,'monthMismatches':0,'categoryConflict':0,'sameMonthReacquisitionHistories':0}
 for h in itertools.product(range(4),repeat=6):
  # 3 synthetic days per month; closed observation at final boundary.
  h=(*h,0);intervals=episodes(h);a=month_set(intervals,3);b=direct_months(h,3);c['worlds']+=1
  if a!=b:c['monthMismatches']+=1
  if len(intervals)>1 and any(x[1]//3==y[0]//3 for x,y in zip(intervals,intervals[1:])):c['sameMonthReacquisitionHistories']+=1
  categories={}
  for m in a:
   values=[k for d,k in enumerate(h) if d//3==m and k]
   if not values:raise ValueError('included month lacks category')
   categories[m]=values[-1]
  for m,last in categories.items():
   direct={k for k in (1,2,3) if any(h[d]==k and all(x in (0,k) for x in h[d+1:min(len(h),(m+1)*3)]) for d in range(m*3,min(len(h),(m+1)*3)))}
   if direct!={last}:c['categoryConflict']+=1
 return c
def run(src,z):
 r=json.load(open(src));k=r['law']+'_'+r['revision'];root=E.fromstring(z.read(k+'/'+k+'.xml'))
 art17=root.xpath('LawBody/MainProvision//Article[@Num="17"]')
 assert len(art17)==1 and '五十銭未満' in ''.join(art17[0].itertext())
 a27=''.join(x['quote'] for x in r['records'] if x['article']=='27' and x['path']==[['Article','27'],['Paragraph','1']])
 assert '五十円未満' in a27 and '当該額に' in a27
 return {'sourceRevision':r['revision'],'externalReference':'https://dspace.jaist.ac.jp/dspace/bitstream/10119/16096/1/fulltext6.pdf','officialExample':'https://www.nenkin.go.jp/service/pamphlet/kyufu.files/LK03.pdf#page=6',
 'article11':compare_periods(),'article27':rounding_compare(),'note':'Article 17 final amount precision and Article 27 standard amount rounding are distinct; published research uses a simplified single rounding step. No individual calculation or legal determination.'}
if __name__=='__main__':
 r=run(sys.argv[1],zipfile.ZipFile(sys.argv[2]));Path(sys.argv[3]).write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['article11'],r['article27'])
