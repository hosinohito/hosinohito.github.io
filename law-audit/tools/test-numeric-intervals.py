import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('n',Path(__file__).with_name('numeric-intervals.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_mixed_units(self):
  self.assertTrue(list(m.pairs('二メートル以上百九十九センチメートル以下'))[0]['empty'])
 def test_decimal(self):
  x=list(m.pairs('二・五メートル以上二百五十センチメートル未満'))[0];self.assertTrue(x['empty'])
 def test_reverse(self):
  x=list(m.pairs('二円以下かつ三円以上'))[0];self.assertTrue(x['empty']);self.assertTrue(x['reverse'])
 def test_closed(self):
  self.assertFalse(list(m.pairs('二円以上二円以下'))[0]['empty'])
 def test_or(self):
  self.assertFalse(list(m.pairs('三円以上又は二円以下')))
 def test_no_list_boundary(self):
  self.assertFalse(list(m.pairs('二十歳未満、二十歳以上')));self.assertFalse(list(m.pairs('文中「二九歳以上十三歳未満」')))
 def test_respective(self):
  self.assertFalse(list(m.pairs('幅と高さがそれぞれ三メートル以上及び二メートル以下。')))
 def test_dimensions(self):
  self.assertFalse(list(m.pairs('三人以上二円以下')))
if __name__=='__main__':unittest.main()
