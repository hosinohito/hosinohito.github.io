import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('typed-rule-ir.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_units(self):
  with self.assertRaises(ValueError):m.type_of(m.op('add',m.v('a'),m.v('b')),{'a':'month','b':'day'})
 def test_offset(self):
  self.assertEqual(m.evaluate(m.op('offset',m.v('a'),m.c('int',1)),{'a':'day'},{'a':3}),4)
 def test_lazy(self):
  expr=m.op('if',m.c('bool',True),m.c('ratio',1),m.op('ratio',m.c('int',1),m.c('int',0)))
  self.assertEqual(m.evaluate(expr,{},{}),1)
 def test_boolean(self):
  with self.assertRaises(ValueError):m.evaluate(m.v('a'),{'a':'bool'},{'a':1})
 def test_round(self):
  self.assertEqual(m.evaluate(m.op('round',m.c('money',1050),m.c('money',100)),{},{}),1100)
if __name__=='__main__':unittest.main()
