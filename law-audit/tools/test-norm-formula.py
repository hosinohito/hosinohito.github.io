import importlib.util,unittest,itertools,zipfile
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-formula.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_all_cases(self):
  rs=m.run(zipfile.ZipFile('laws.zip'),'output/norm-v2.jsonl.gz')['rules']
  self.assertEqual(len(rs),3)
  r=rs[0]
  for a,b,c in itertools.product((False,True),repeat=3):
   expect='inactive' if not(a and b) else 'satisfied' if c else 'violated'
   self.assertEqual(m.effect(r,{'no_action_within_60_days':a,'request_from_eligible_person':b},{'notify_reasons':c}),expect)
  r=rs[1]
  for a,b,c in itertools.product((False,True),repeat=3):
   self.assertEqual(m.effect(r,{'creditor_timely_objection':True},{'pay':a,'provide_security':b,'trust_assets':c}),'satisfied' if a or b or c else 'violated')
  r=rs[2]
  for a,b in itertools.product((False,True),repeat=2):
   self.assertEqual(m.effect(r,{'necessary_to_audit':True},{'request_report':a,'inspect_assets':b}),'available')
 def test_unknown(self):
  p=m.OR(m.atom('a'),m.atom('b'));self.assertEqual(m.unknown(p,{'a':True}),[True]);self.assertEqual(m.unknown(p,{'a':False}),[False,True])
 def test_empty(self):
  with self.assertRaises(ValueError):m.truth(m.AND(),{})
if __name__=='__main__':unittest.main()
