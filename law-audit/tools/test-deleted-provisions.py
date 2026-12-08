import importlib.util,unittest
from lxml import etree as E
s=importlib.util.spec_from_file_location('d','deleted-provisions.py');d=importlib.util.module_from_spec(s);s.loader.exec_module(d)
class Test(unittest.TestCase):
 def test_placeholder(self):
  r=E.fromstring('<Law><LawBody><MainProvision><Article Num="1"><ArticleTitle>第一条</ArticleTitle><Paragraph Num="1"><ParagraphNum/><ParagraphSentence><Sentence>削除</Sentence></ParagraphSentence></Paragraph></Article></MainProvision></LawBody></Law>')
  x=list(d.scan(r));self.assertEqual(len(x),2);self.assertEqual(x[0][1],(('Article','1'),))
 def test_not_placeholder(self):
  r=E.fromstring('<Law><LawBody><MainProvision><Article Num="1"><ArticleTitle>第一条</ArticleTitle><Paragraph Num="1"><ParagraphSentence><Sentence>削除する。</Sentence></ParagraphSentence></Paragraph></Article></MainProvision></LawBody></Law>')
  self.assertEqual(list(d.scan(r)),[])
 def test_amendment_quote(self):
  r=E.fromstring('<Law><LawBody><MainProvision><AmendProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence>削除</Sentence></ParagraphSentence></Paragraph></Article></AmendProvision></MainProvision></LawBody></Law>')
  self.assertEqual(list(d.scan(r)),[])
if __name__=='__main__':unittest.main()
