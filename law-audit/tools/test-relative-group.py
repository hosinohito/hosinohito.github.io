import importlib.util,unittest
from lxml import etree as E
s=importlib.util.spec_from_file_location('r','relative-group-refs.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r)
def root(q):
 return E.fromstring('<Law><LawBody><MainProvision><Article Num="1">'+''.join(f'<Paragraph Num="{n}"><ParagraphSentence><Sentence>{q if n==3 else "甲"}</Sentence></ParagraphSentence></Paragraph>' for n in range(1,6))+'</Article></MainProvision></LawBody></Law>')
class Test(unittest.TestCase):
 def test_previous(self):
  x=list(r.scan(root('前二項の規定。')))[0];self.assertEqual([t[-1][1] for t in x['targets']],['1','2'])
 def test_next(self):
  x=list(r.scan(root('次二項の規定。')))[0];self.assertEqual([t[-1][1] for t in x['targets']],['4','5'])
 def test_all(self):self.assertEqual(len(list(r.scan(root('前各項の規定。')))[0]['targets']),2)
 def test_boundary(self):self.assertEqual(list(r.scan(root('前三項の規定。')))[0]['status'],'boundary')
if __name__=='__main__':unittest.main()
