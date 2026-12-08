import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-outer-effects.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_types(self):
  tests=[('甲（乙をいう。）は、なお従前の例による。','transition-preserved'),('甲は、乙と読み替えるものとする。','reading-replacement'),('甲の場合には、この限りでない。','exception-reference'),('甲（乙をいう。）であること。','list-condition')]
  for q,k in tests:self.assertEqual(m.parse(q),k)
 def test_no_marker(self):self.assertIsNone(m.parse('甲（乙をいう。）'))
if __name__=='__main__':unittest.main()
