import importlib.util,json,unittest
from pathlib import Path
p=Path(__file__).with_name('amendment-text.py');s=importlib.util.spec_from_file_location('amend',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_parse(self):
  self.assertEqual(m.parse('第十条の二第二項第三号の四中「甲」を「乙」に改める。')['path'],[('Article','10_2'),('Paragraph','2'),('Item','3_4')])
 def test_refuse(self):
  for s in ['第十条を削る。','第十条第一号第三項中「甲」を「乙」に改める。','第十条中「甲」を「乙」に改める。第十一条を削る。']:
   with self.assertRaises(ValueError):m.parse(s)
 def test_fixture(self):
  root=Path(__file__).parent
  if not (root/'election-pre2021.json').exists():self.skipTest('official fixtures unavailable')
  before=json.load(open(root/'election-pre2021.json'));after=json.load(open(root/'election-fixed.json'));commands=json.load(open(root/'election-correction-commands.json'))
  r=m.compare(before,after,commands)
  self.assertEqual(len(r['applied']),2);self.assertEqual(r['unmatchedMainPaths'],0);self.assertEqual(r['unmatchedPaths'],1);self.assertFalse(r['issues'])
  r=m.compare(before,after,commands+[commands[0]])
  self.assertEqual(len(r['issues']),1);self.assertEqual(r['issues'][0]['reason'],'text occurrence not unique')
if __name__=='__main__':unittest.main()
