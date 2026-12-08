import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('c',Path(__file__).with_name('context-refs.py'));c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
def scan(q):
 x=E.fromstring(('<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence Num="1">甲。</Sentence></ParagraphSentence></Paragraph><Paragraph Num="2"><ParagraphSentence><Sentence Num="1">'+q+'</Sentence></ParagraphSentence></Paragraph></Article></MainProvision></LawBody></Law>').encode())
 return list(c.scan(x))
class Tests(unittest.TestCase):
 def test_previous(self):
  r=scan('前項の規定により同項の措置を行う。')[0];self.assertEqual(r['status'],'resolved');self.assertEqual(r['target'][-1],('Paragraph','1'))
 def test_explicit(self):
  self.assertEqual(scan('第一項の事項は同項の規定による。')[0]['status'],'resolved')
 def test_interference(self):
  self.assertEqual(scan('前項及び第二項の規定による同項の事項。')[0]['status'],'intervening-context')
 def test_quote(self):
  self.assertEqual(scan('前項中「同項」を改める。')[0]['status'],'intervening-context')
 def test_no_leading(self):
  self.assertEqual(scan('当該措置は同項による。')[0]['status'],'no-leading-antecedent')
 def test_missing(self):
  self.assertEqual(scan('第三項の場合は同項による。')[0]['status'],'antecedent-unresolved')
if __name__=='__main__':unittest.main()
