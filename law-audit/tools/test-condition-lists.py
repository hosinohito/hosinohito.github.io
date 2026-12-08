import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('c',Path(__file__).with_name('condition-lists.py'));c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
class Tests(unittest.TestCase):
 def test_any(self):self.assertEqual(c.classify('次の各号のいずれかに該当するとき。'),'any')
 def test_all(self):self.assertEqual(c.classify('次に掲げる要件のいずれにも該当するとき。'),'all')
 def test_unqualified(self):self.assertIsNone(c.classify('次に掲げる事項を記載する。'))
 def test_children(self):
  root=E.fromstring('<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence Num="1">次の各号のいずれかに該当するとき。</Sentence></ParagraphSentence><Item Num="1"><ItemSentence><Sentence>甲。</Sentence></ItemSentence></Item><Item Num="2"><ItemSentence><Sentence>乙。</Sentence></ItemSentence></Item></Paragraph></Article></MainProvision></LawBody></Law>'.encode())
  self.assertEqual(list(c.scan(root))[0]['itemCount'],2)
if __name__=='__main__':unittest.main()
