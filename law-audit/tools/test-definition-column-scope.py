import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('definition-column-scope.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def setUp(self):
  self.r=E.fromstring('<MainProvision><Chapter Num="1"><Article Num="1"><Paragraph Num="1"><Item Num="1"/><Item Num="2"/></Paragraph><Paragraph Num="2"/></Article></Chapter><Chapter Num="2"><Article Num="2"><Paragraph Num="1"/></Article><Article Num="2_2"><Paragraph Num="1"/></Article></Chapter></MainProvision>');self.a=self.r.xpath('.//Article[@Num="1"]')[0];self.p=self.a.findall('Paragraph')[1]
 def test_para(self):
  self.assertEqual(m.scope_expression(self.r,self.a,self.p,'前項及びこの項'),{('1','1'),('1','2')})
 def test_item_conservative(self):
  self.assertEqual(m.scope_expression(self.r,self.a,self.p,'前項第一号及び第二号並びにこの項'),{('1','1'),('1','2')})
  self.assertIsNone(m.scope_expression(self.r,self.a,self.p,'前項第三号'))
 def test_chapter(self):
  self.assertEqual(m.scope_expression(self.r,self.a,self.p,'次章'),{('2','1'),('2_2','1')})
 def test_range(self):
  self.assertEqual(m.scope_expression(self.r,self.a,self.p,'この条から第二条の二まで'),{('1','1'),('1','2'),('2','1'),('2_2','1')})
 def test_disjoint(self):
  self.assertFalse(m.scope_expression(self.r,self.a,self.p,'第一章')&m.scope_expression(self.r,self.a,self.p,'第二章'))
if __name__=='__main__':unittest.main()
