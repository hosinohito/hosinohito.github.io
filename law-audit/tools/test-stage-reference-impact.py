import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('stage-reference-impact.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
A=(('Article','2'),('Paragraph','3'),('Item','2'));B=A+(('Subitem1','2'),)
K=(('MainProvision','',1),A)
class T(unittest.TestCase):
 def test_literal(self):
  self.assertEqual(list(m.references('金融商品取引法第二条第三項第二号に規定する',{})),[A])
 def test_label(self):
  self.assertEqual(list(m.references('金融商品取引法第二条第三項第二号ロに規定する',{(A,'ロ'):B})),[B])
  self.assertEqual(list(m.references('金融商品取引法第二条第三項第二号ロに規定する',{})),[])
 def test_range(self):
  self.assertEqual(list(m.references('金融商品取引法第二条から第三条まで',{})),[])
 def test_absence(self):
  source={K:['金融商品取引法第二条第三項第二号に規定する']};r=m.assess(source,source,{K:['旧']},{})
  self.assertEqual(r['counts']['newly-absent'],1)
if __name__=='__main__':unittest.main()
