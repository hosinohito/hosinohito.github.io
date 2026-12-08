import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('pension-choice-model.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_guard(self):
  r=m.enumerate_states();self.assertEqual(r['guard-at-decision']['doubleReleaseStateCount'],0)
 def test_application_effect(self):
  s=m.step(m.State(),('deem-application','A'));self.assertIn('A',s.pending);self.assertNotIn('A',s.released)
 def test_withdraw(self):
  s=m.step(m.step(m.State(),('apply','A')),('decide','A'));self.assertEqual(m.step(s,('withdraw','A')).released,frozenset())
if __name__=='__main__':unittest.main()
