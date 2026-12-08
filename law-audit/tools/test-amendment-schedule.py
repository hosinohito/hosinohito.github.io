import importlib,unittest,json
from pathlib import Path
m=importlib.import_module('amendment-schedule')
OLD='労働者派遣事業の適正な運営の確保及び派遣労働者の就業条件の整備等に関する法律'
NEW='労働者派遣事業の適正な運営の確保及び派遣労働者の保護等に関する法律'
L='360AC0000000088'
# Only the title and relevant anchor are modelled, not the entire law.
initial={L:{'title':OLD,'6.1':'限る。）'}}
events={'A':[m.Op(L,'title',OLD,NEW)],'B':[m.Op(L,'6.1','限る。）','限る。）及び第五十二条',OLD)]}
adjustments=[('B',m.Adjustment('A',0,'expected_title',OLD,NEW))]
class Tests(unittest.TestCase):
 def test_both_orders(self):
  r=m.audit(initial,events,adjustments);self.assertEqual(r['status'],'all-pass');self.assertEqual(r['distinctSuccessfulStates'],1)
 def test_no_adjustment(self):
  r=m.audit(initial,events);self.assertEqual(r['status'],'order-dependent');self.assertEqual([x['status'] for x in r['results']],['title-mismatch','pass'])
 def test_earlier_date(self):
  self.assertEqual(m.audit(initial,events,adjustments,{'A':1,'B':2})['status'],'all-pass')
 def test_later_date(self):
  self.assertEqual(m.audit(initial,events,adjustments,{'A':2,'B':1})['status'],'all-pass')
 def test_same_day(self):
  r=m.audit(initial,events,adjustments,{'A':1,'B':1});self.assertTrue(r['sameDayOrderUnspecified']);self.assertEqual(r['status'],'order-dependent')
 def test_atomic_failure(self):
  r=m.execute(initial,events,('A','B'));self.assertEqual(r['status'],'title-mismatch');self.assertEqual(initial[L]['title'],OLD)
 def test_missing_anchor(self):
  self.assertEqual(m.execute({L:{'title':OLD,'6.1':'other'}},events,('B','A'))['status'],'anchor-mismatch')
if __name__=='__main__':unittest.main()
