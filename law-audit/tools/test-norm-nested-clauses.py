import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-nested-clauses.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_nested(self):
  q='甲（乙をいう。以下同じ。）は、報告をしなければならない。'
  r=m.layers(q);self.assertEqual(len(r['definitions']),1);self.assertEqual(r['outerMarker']['type'],'duty')
 def test_quote(self):
  q='甲（「乙をいう。」を引用する。）は、報告しなければならない。'
  self.assertEqual(m.layers(q)['definitions'],[])
 def test_deduplicate(self):
  q='甲（乙（丙をいう。）をいう。）は、報告しなければならない。'
  self.assertEqual(len(m.layers(q)['definitions']),2)
 def test_keep_term(self):
  q='「甲」とは、乙をいう。';r=m.layers(q);self.assertEqual(r['outerMarker']['type'],'definition')
if __name__=='__main__':unittest.main()
