import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('temporal-event-branches.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_actual(self):
  r=m.run('output/pension-benchmark-baseline.json');self.assertEqual(len(r['article8']['branches']),3);self.assertEqual(r['article9']['timing']['defaultOffset'],1);self.assertEqual(r['article9']['timing']['exceptionOffset'],0)
 def test_no_implicit(self):
  self.assertIsNone(m.branches('甲は、報告する。'))
if __name__=='__main__':unittest.main()
