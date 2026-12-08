import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-event-effects.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_acquisition(self):
  self.assertEqual(m.parse('要件を満たした日に、資格を取得する。')['type'],'qualification-acquisition')
 def test_cessation(self):
  r=m.parse('要件を満たした日の翌日に、資格を喪失する。');self.assertEqual(r['type'],'qualification-cessation');self.assertIn('翌日',r['eventTimingMarkers'])
 def test_period(self):
  self.assertEqual(m.parse('翌月から始め、翌年の月で終るものとする。')['type'],'period-start-end')
 def test_quote(self):self.assertIsNone(m.parse('「資格を取得する」'))
if __name__=='__main__':unittest.main()
