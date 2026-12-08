import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('condition-exclusion-links.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def setUp(self):
  self.root=E.fromstring('<MainProvision><Article Num="1"><Paragraph Num="1"/><Paragraph Num="2" Delete="true"/><Paragraph Num="3"/></Article><Article Num="2"><Paragraph Num="1"/></Article></MainProvision>')
 def test_previous(self):
  n=m.locate(self.root,[['Article','1'],['Paragraph','3']]);self.assertIsNone(m.related(n,'前項'))
 def test_next_article(self):
  n=m.locate(self.root,[['Article','1'],['Paragraph','3']]);self.assertEqual(m.related(n,'次条').get('Num'),'2')
 def test_boundary(self):
  n=m.locate(self.root,[['Article','1'],['Paragraph','1']]);self.assertIsNone(m.related(n,'前項'))
 def test_explicit(self):
  self.assertIsNotNone(m.RX.fullmatch('前項の場合以外の場合には'));self.assertIsNone(m.RX.fullmatch('前項の規定を適用しない'))
if __name__=='__main__':unittest.main()
