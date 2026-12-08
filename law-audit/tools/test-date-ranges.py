import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('ranges',Path(__file__).with_name('date-ranges.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_forward(self): self.assertFalse(next(m.intervals('令和六年四月一日から令和六年五月一日まで'))['reverse'])
 def test_reverse(self): self.assertTrue(next(m.intervals('令和六年四月二日から同月一日まで'))['reverse'])
 def test_same_year(self): self.assertEqual(next(m.intervals('令和六年四月一日から同年五月一日まで'))['end'],'2024-05-01')
 def test_same_day(self): self.assertTrue(next(m.intervals('令和六年四月一日から一日まで'))['sameDay'])
 def test_invalid(self): self.assertEqual(list(m.intervals('令和六年四月一日から同月三十一日まで')),[])
 def test_quote(self): self.assertEqual(list(m.intervals('「令和六年四月一日から同月二日まで」とあるのは')),[])
if __name__=='__main__':unittest.main()
