import importlib.util,unittest,sys,zipfile
from pathlib import Path
s=importlib.util.spec_from_file_location('b',Path(__file__).with_name('effective-schedule-bridge.py'));m=importlib.util.module_from_spec(s);sys.modules['b']=m;s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_missing(self):self.assertIsNone(m.condition({'priorEventText':'a','laterEventText':'b'},{'a':'A'},{'A':'2012-10-01'}))
 def test_equal(self):self.assertFalse(m.condition({'priorEventText':'a','laterEventText':'b'},{'a':'A','b':'B'},{'A':'2012-10-01','B':'2012-10-01'}))
 def test_exclusion(self):
  row={'priorEventText':'a','laterEventText':'b','conditionExclusion':'前項に規定する場合を除く。'}
  aliases={'a':'A','b':'B'};dates={'A':'2012-10-01','B':'2012-10-30'}
  self.assertFalse(m.condition(row,aliases,dates,True));self.assertIsNone(m.condition(row,aliases,dates));self.assertTrue(m.condition(row,aliases,dates,False))
 def test_actual(self):
  q=m.actual(zipfile.ZipFile('laws.zip'));self.assertEqual(q['actualOrder']['conditions'],[True,False]);self.assertEqual(q['counterfactualMiddle']['conditions'],[False,True]);self.assertEqual(q['counterfactualLate']['conditions'],[False,False])
if __name__=='__main__':unittest.main()
