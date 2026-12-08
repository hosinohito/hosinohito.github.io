import unittest,importlib.util
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('table-item-refs.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def root(text):
 return E.fromstring(('<Law><LawBody><MainProvision><Article Num="47"><Paragraph Num="1"><TableStruct><Table>'+text+'</Table></TableStruct></Paragraph></Article></MainProvision></LawBody></Law>').encode())
def row(label):return '<TableRow><TableColumn><Sentence>'+label+'</Sentence></TableColumn><TableColumn><Sentence>鉄道運送</Sentence></TableColumn></TableRow>'
class Tests(unittest.TestCase):
 def test_label(self):self.assertIn('13',m.rows(root(row('十三　命令')),'47','1'))
 def test_no_space(self):self.assertNotIn('3',m.rows(root(row('三十万円')),'47','1'))
 def test_repeat(self):self.assertEqual(len(m.rows(root(row('一　登録')+row('一　届出')),'47','1')['1']),2)
 def test_scope(self):self.assertEqual(m.rows(root(row('一　登録')),'47','2'),{})
if __name__=='__main__':unittest.main()
