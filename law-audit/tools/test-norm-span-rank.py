import importlib.util,unittest
from pathlib import Path
def load(k):
 s=importlib.util.spec_from_file_location(k,Path(__file__).with_name(k+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
m=load('norm-span-rank');l=load('norm-span-lattice-v2')
class T(unittest.TestCase):
 def test_join(self):
  q='甲は、Aのとき、又はBのときは、報告しなければならない。'
  self.assertEqual(m.choose(l.lattice(q)),[(1,2)])
 def test_context(self):
  q='Cの場合において、Aのとき、又はBのときは、報告しなければならない。'
  self.assertEqual(m.choose(l.lattice(q)),[(0,0),(1,2)])
 def test_parenthetical_context(self):
  q='甲は、Cの場合（Dを除く。）においても、Aのときは、報告しなければならない。'
  self.assertEqual(m.choose(l.lattice(q)),[(1,1),(2,2)])
if __name__=='__main__':unittest.main()
