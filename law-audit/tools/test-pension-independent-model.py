import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('pension-independent-model.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_class1_guard(self):
  r=m.compare_acquisition()['counts'];self.assertEqual(r['guarded_mismatches'],0);self.assertGreater(r['unguarded_mismatches'],0)
 def test_month_boundary(self):
  self.assertEqual(m.pay_period(1,5,3,3),{2,3,4,5});self.assertEqual(m.pay_period(1,5,3,4),{2,3,5})
 def test_approval_domain(self):
  r=m.compare_backpayment_boundaries();self.assertEqual(r['restricted_month_domain_and_prerequisites_mismatches'],0)
 def test_discretion(self):
  r=m.compare_application_effect();self.assertEqual(r['eligibility_formula_mismatches'],0);self.assertGreater(r['eligible_not_decided'],0)
if __name__=='__main__':unittest.main()
