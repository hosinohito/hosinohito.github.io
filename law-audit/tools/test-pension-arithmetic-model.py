import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('pension-arithmetic-model.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_official(self):
  r=m.rounding_compare()['officialExample'];self.assertEqual(r['sourceAmount'],r['referenceAmount']);self.assertNotEqual(r['sourceAmount'],r['simplifiedRounding'])
 def test_period(self):
  r=m.compare_periods();self.assertEqual(r['monthMismatches'],0);self.assertEqual(r['categoryConflict'],0)
 def test_domain(self):
  with self.assertRaises(ValueError):m.weighted(470,30,0,0,0)
if __name__=='__main__':unittest.main()
