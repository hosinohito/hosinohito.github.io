import importlib.util,unittest
s=importlib.util.spec_from_file_location('r','deleted-reference-review.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
class Test(unittest.TestCase):
 def setUp(self):self.x={'sourceLaw':'A','targetLaw':'B','sourceArticle':'1','target':['6','2'],'literal':'第六条第二項'}
 def test_exact(self):self.assertEqual(r.scan(self.x,'試験法','試験法第六条第二項に規定する。')[0],'exact-literal-deleted-target')
 def test_old(self):self.assertEqual(r.scan(self.x,'試験法','旧試験法第六条第二項に規定する。')[0],'historical-or-replacement-context')
 def test_prefix(self):self.assertEqual(r.scan(self.x,'試験法','別の試験法第六条第二項第一号に規定する。')[0],'unresolved-context')
 def test_internal(self):
  self.x.update(targetLaw='A')
  self.assertEqual(r.scan(self.x,'試験法','第六条第二項に規定する。')[0],'exact-literal-deleted-target')
if __name__=='__main__':unittest.main()
