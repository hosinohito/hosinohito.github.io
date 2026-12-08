import importlib.util,unittest
from lxml import etree as E
s=importlib.util.spec_from_file_location('a','application-cycles.py');a=importlib.util.module_from_spec(s);s.loader.exec_module(a)
def root(x,y):
 return E.fromstring('<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence>'+x+'</Sentence></ParagraphSentence></Paragraph></Article><Article Num="2"><Paragraph Num="1"><ParagraphSentence><Sentence>'+y+'</Sentence></ParagraphSentence></Paragraph></Article></MainProvision></LawBody></Law>')
class Test(unittest.TestCase):
 def test_cycle(self):
  r=list(a.scan(root('第二条第一項の規定は、甲について準用する。','第一条第一項の規定は、乙について準用する。')))[0]
  self.assertEqual(len(r['cycles']),1)
 def test_self(self):
  self.assertEqual(len(list(a.scan(root('第一条第一項の規定は、甲について準用する。','乙。')))[0]['cycles']),1)
 def test_mixed(self):
  self.assertEqual(len(list(a.scan(root('第二条第一項の規定は、第四条の場合に準用する。','第一条第一項の規定は、乙について準用する。')))[0]['cycles']),0)
 def test_chain(self):
  self.assertEqual(a.cycles([(1,2),(2,3)]),[])
if __name__=='__main__':unittest.main()
