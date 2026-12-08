import importlib.util,unittest,datetime as dt
from pathlib import Path
s=importlib.util.spec_from_file_location('d',Path(__file__).with_name('prelaw-deadlines.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_date(self): self.assertEqual(m.date('令和六年十二月三十一日'),dt.date(2024,12,31))
 def test_era(self): self.assertIsNone(m.date('平成三十一年五月一日'))
 def test_lower(self): self.assertEqual(m.lower('令和元年法律第十号'),dt.date(2019,5,1))
 def test_deadline(self):self.assertEqual(len(list(m.deadlines('令和五年三月一日までに申請しなければならない。'))),1)
 def test_history(self): self.assertEqual(list(m.deadlines('令和五年三月一日に公布された。')),[])
 def test_quote(self): self.assertEqual(list(m.deadlines('「令和五年三月一日までに申請しなければならない」とあるのは')),[])
if __name__=='__main__':unittest.main()
