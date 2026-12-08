import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('temporal',Path(__file__).with_name('temporal-reference.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def r(id,day): return {'law_revision_id':id,'amendment_enforcement_date':day}
class Test(unittest.TestCase):
 def test_before_first(self): self.assertEqual(m.effective([r('a','2020-01-01')],'2019-12-31'),[])
 def test_enforcement_not_publication(self): self.assertEqual(m.effective([r('a','2020-01-01'),r('b','2021-01-01')],'2020-12-31'),['a'])
 def test_same_day(self): self.assertEqual(m.inspect([r('a','2020-01-01'),r('b','2020-01-01')],'2020-01-01',{},())['status'],'missing-xml')
 def test_missing(self): self.assertEqual(m.inspect([r('a','2020-01-01'),r('b','2021-01-01')],'2021-01-01',{'a':{}},())['status'],'missing-xml')
 def test_consensus(self):
  old=m.d.inventory
  try:
   path=(('Article','1'),)
   m.d.inventory=lambda j: {(('MainProvision','',1),path):[j]} if j else {}
   rows=[r('a','2020-01-01'),r('b','2020-01-01')]
   self.assertEqual(m.inspect(rows,'2020-01-01',{'a':'same','b':'same'},path)['status'],'present')
   self.assertEqual(m.inspect(rows,'2020-01-01',{'a':'x','b':'y'},path)['status'],'ambiguous')
   self.assertEqual(m.inspect(rows,'2020-01-01',{'a':'','b':''},path)['status'],'absent')
  finally:m.d.inventory=old
if __name__=='__main__':unittest.main()
