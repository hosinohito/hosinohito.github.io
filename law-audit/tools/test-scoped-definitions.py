import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('scopes',Path(__file__).with_name('scoped-definitions.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def wrap(body): return E.fromstring(('<Law><LawBody><MainProvision>'+body+'</MainProvision></LawBody></Law>').encode())
def d(scope,desc):
 return '<Article><Paragraph><ParagraphSentence><Sentence>この'+scope+'において、次の各号に掲げる用語の意義は、当該各号に定めるところによる。</Sentence></ParagraphSentence><Item><ItemSentence><Column><Sentence>対象者</Sentence></Column><Column><Sentence>'+desc+'をいう。</Sentence></Column></ItemSentence></Item></Paragraph></Article>'
class T(unittest.TestCase):
 def test_same(self):
  r=list(m.definitions(wrap(d('法律','甲')+d('法律','乙'))));self.assertEqual(len(r),2);self.assertEqual(next(m.review(r))['relation'],'same-scope')
 def test_disjoint(self):
  r=list(m.definitions(wrap('<Chapter>'+d('章','甲')+'</Chapter><Chapter>'+d('章','乙')+'</Chapter>')));self.assertEqual(list(m.review(r)),[])
 def test_nested(self):
  r=list(m.definitions(wrap(d('法律','甲')+'<Chapter>'+d('章','乙')+'</Chapter>')));self.assertEqual(next(m.review(r))['relation'],'nested-scope')
 def test_identical(self): self.assertEqual(list(m.review(list(m.definitions(wrap(d('法律','甲')+d('法律','甲')))))),[])
 def test_inline(self):
  r=wrap('<Article><Paragraph><ParagraphSentence><Sentence>この法律において「甲」とは、乙をいう。</Sentence></ParagraphSentence></Paragraph></Article>')
  self.assertEqual(list(m.definitions(r))[0]['description'],'乙')
 def test_alias(self):
  r=wrap('<Article><Paragraph><ParagraphSentence><Sentence>対象の事業（以下この法律において「事業」という。）を行う。</Sentence></ParagraphSentence></Paragraph></Article>')
  self.assertEqual(list(m.definitions(r))[0]['term'],'事業')
if __name__=='__main__':unittest.main()
