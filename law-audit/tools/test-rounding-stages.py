import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('rounding-stages.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_sequence(self):self.assertIsNotNone(m.classify('額に端数が生じたときは切り捨てる。当該額に率を乗じる。'))
 def test_reverse(self):self.assertIsNone(m.classify('当該額に率を乗じ、端数を切り捨てる。'))
if __name__=='__main__':unittest.main()
