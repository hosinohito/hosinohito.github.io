import importlib.util,unittest
from pathlib import Path
sp=importlib.util.spec_from_file_location('f',Path(__file__).with_name('conflicting-figures.py'));f=importlib.util.module_from_spec(sp);sp.loader.exec_module(f)
class Test(unittest.TestCase):
 def test_amounts(self):
  a=f.signature('申請に必要な手数料は千円とする。その他の手続は不要とする。')
  b=f.signature('申請に必要な手数料は二千円とする。その他の手続は不要とする。')
  self.assertEqual(a[0],b[0]);self.assertNotEqual(a[1],b[1])
 def test_context_difference(self):
  a=f.signature('個人の申請に必要な手数料は千円とする。その他の手続は不要とする。')
  b=f.signature('法人の申請に必要な手数料は二千円とする。その他の手続は不要とする。')
  self.assertNotEqual(a[0],b[0])
 def test_quoted(self): self.assertIsNone(f.signature('「申請手数料は千円とする。」とするものとする。'))
 def test_multiple(self): self.assertIsNone(f.signature('申請に必要な手数料は千円又は二千円とする。'))
 def test_not_duration(self):
  self.assertIsNone(f.signature('図面に使用する縮尺は、原則として二千分の一とすること。'))
  self.assertIsNone(f.signature('物品のエネルギー消費効率が令和四年度基準以上であること。'))
if __name__=='__main__':unittest.main()
