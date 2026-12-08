import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('norm-span-lattice.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_lossless(self):
  q='管理者（甲、乙を含む。）は，条件を満たすときは、報告しなければならない。';r=m.lattice(q)
  for p in r['segments']:self.assertEqual(q[p['start']:p['end']],p['text'])
 def test_ambiguity(self):
  r=m.lattice('甲は、条件を満たさず、又は条件Bを満たすときは、報告しなければならない。')
  self.assertEqual(r['conditions'][0]['startSegments'],[0,1,2]);self.assertEqual(r['topicCandidates'],[0])
 def test_two_anchors(self):
  r=m.lattice('条件Aの場合においても、条件Bのときは、報告することができる。')
  self.assertEqual([x['startSegments'] for x in r['conditions']],[[0],[1]])
 def test_modal(self):
  q='甲は、報告をしなければならない。';r=m.lattice(q);a=r['modality'];self.assertEqual(q[a['start']:a['end']],'しなければならない')
if __name__=='__main__':unittest.main()
