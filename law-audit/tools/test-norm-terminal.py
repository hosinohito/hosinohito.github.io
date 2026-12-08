import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-terminal.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_types(self):
  for q,t in [('物とは、有体物をいう。','definition'),('行為は無効とみなす。','effect'),('甲は、権利を有する。','right'),('甲は、提出することを要しない。','exemption'),('甲は、書類を備え置かなければならない。','duty')]:self.assertEqual(m.parse(q)['type'],t)
 def test_quoted(self):
  self.assertIsNone(m.parse('定義語は「権利を有する」'))
 def test_effort(self):
  self.assertEqual(m.parse('甲は、改善するよう努めなければならない。')['type'],'effort')
 def test_topic(self):
  self.assertEqual(m.parse('甲は、書類を提出しなければならない。')['topicCandidates'],[0])
if __name__=='__main__':unittest.main()
