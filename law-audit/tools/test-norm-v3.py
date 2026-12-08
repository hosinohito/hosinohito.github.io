import importlib.util,unittest,gzip,json
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-v3.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_linked(self):
  r=m.merge('管理者は、条件Aを満たさず、又は条件Bを満たさないときは、報告しなければならない。')
  self.assertEqual(r['conditions'],['条件Aを満たさず、又は条件Bを満たさないときは']);self.assertEqual(r['action'],'報告する')
 def test_nested(self):
  r=m.merge('甲は、条件Aの場合において、条件Bを満たすとき、又は条件Cを満たすときは、報告することができる。')
  self.assertEqual(r['conditions'],['条件Aの場合において','条件Bを満たすとき、又は条件Cを満たすときは'])
 def test_ambiguous(self):
  r=m.merge('甲は、又は条件Cを満たすときは、報告することができる。');self.assertIn('unresolved-condition-start',r['flags'])
 def test_unchanged(self):
  self.assertIsNone(m.merge('管理者は、報告しなければならない。'))
 def test_civil_case(self):
  for l in gzip.open('output/norm-v2.jsonl.gz','rt'):
   r=json.loads(l)
   if r['law']=='408AC0000000109' and r['path'][0][1]=='24' and r['type']=='inability':
    self.assertEqual(m.merge(r['quote'])['action'],'その裁判官を忌避する');return
  self.fail('source row missing')
if __name__=='__main__':unittest.main()
