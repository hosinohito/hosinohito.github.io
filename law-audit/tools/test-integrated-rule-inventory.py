import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('integrated-rule-inventory.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_no_marker(self):self.assertIsNone(m.components('甲である。',[],[]))
 def test_event_only(self):self.assertEqual(m.status(m.components('資格を取得する。',[],[])),'event')
 def test_nested_distinct(self):
  c=m.components('甲（乙をいう。）は、報告しなければならない。',['definition'],['duty'])
  self.assertEqual(c['terminalLabel'],'duty');self.assertEqual(c['nestedDefinitionCount'],1)
 def test_space_normalization(self):self.assertEqual(m.key('a','b',0,[('Article','1')],'1','甲 乙'),m.key('a','b',0,[('Article','1')],'1','甲乙'))
if __name__=='__main__':unittest.main()
