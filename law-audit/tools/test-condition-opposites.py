import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('condition-opposites.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_match(self):
  for a,b in [('資格を有すること','資格を有しないこと'),('条件に該当すること','条件に該当しないこと'),('登録していること','登録していないこと')]:
   p,q=m.predicate(a),m.predicate(b);self.assertEqual(p[0],q[0]);self.assertEqual((p[1],q[1]),(True,False))
 def test_deictic(self):
  self.assertIsNone(m.predicate('当該資格を有すること'))
 def test_subject(self):
  self.assertNotEqual(m.predicate('甲の資格を有すること')[0],m.predicate('乙の資格を有しないこと')[0])
 def test_structure(self):
  root=E.fromstring('<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence Num="1">次の各号のいずれにも該当すること。</Sentence></ParagraphSentence><Item Num="1"><ItemSentence><Sentence>資格を有すること。</Sentence></ItemSentence></Item><Item Num="2"><ItemSentence><Sentence>資格を有しないこと。</Sentence></ItemSentence></Item></Paragraph></Article></MainProvision></LawBody></Law>')
  rows=list(m.scan(root));self.assertEqual(len(rows),1);self.assertEqual({x[0] for x in next(iter(rows[0][1].values()))},{True,False})
if __name__=='__main__':unittest.main()
