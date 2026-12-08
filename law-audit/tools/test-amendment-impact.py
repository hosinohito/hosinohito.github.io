import importlib.util,unittest
s=importlib.util.spec_from_file_location('i','amendment-impact.py');i=importlib.util.module_from_spec(s);s.loader.exec_module(i)
S=('MainProvision','',1)
def k(n):return S,(('Article',str(n)),)
class Test(unittest.TestCase):
 def test_reused(self):
  old={k(1):['第一条に定める。'],k(2):['二'],k(3):['第二条の規定による。']}
  ops,_=i.u.parse('第二条を削り、第三条を第二条とする。')
  hits=i.check(old,ops)
  self.assertEqual(len(hits),1);self.assertEqual(hits[0]['kind'],'retargeted')
 def test_absent(self):
  old={k(1):['第二条の規定による。'],k(2):['二']}
  ops,_=i.u.parse('第二条を削る。')
  self.assertEqual(i.check(old,ops)[0]['kind'],'absent')
 def test_corrected(self):
  old={k(1):['第二条の規定による。'],k(2):['二']}
  ops,_=i.u.parse('第二条を第三条とし、第一条中「第二条」を「第三条」に改める。')
  self.assertEqual(i.check(old,ops),[])
 def test_identity_despite_text_change(self):
  old={k(1):['第二条の規定による。'],k(2):['二']}
  ops,_=i.u.parse('第二条中「二」を「新」に改め、同条を第三条とする。')
  self.assertEqual(i.check(old,ops)[0]['oldTargetNow'],k(3))
if __name__=='__main__':unittest.main()
