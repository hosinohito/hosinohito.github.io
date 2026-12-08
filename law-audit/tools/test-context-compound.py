import importlib.util,unittest
from lxml import etree as E
s=importlib.util.spec_from_file_location('c','context-compound-refs.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
def root(text):
 return E.fromstring(f'<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence>{text}</Sentence></ParagraphSentence></Paragraph><Paragraph Num="2"><Item Num="1"><ItemSentence><Sentence>甲</Sentence></ItemSentence></Item><Item Num="2"><ItemSentence><Sentence>乙</Sentence></ItemSentence></Item></Paragraph></Article></MainProvision></LawBody></Law>')
class Test(unittest.TestCase):
 def test_full(self):
  x=list(c.scan(root('第一条第二項第一号の規定及び同項第二号の規定。')))
  self.assertEqual(len(x),1);self.assertEqual(x[0]['target'],(('Article','1'),('Paragraph','2'),('Item','2')))
 def test_different(self):
  self.assertEqual(list(c.scan(root('第一条第二項第一号の規定及び第二条の規定及び同項第二号の規定。'))),[])
 def test_unknown(self):
  self.assertEqual(list(c.scan(root('第一条第二項第一号の規定及び同項第三号の規定。'))),[])
 def test_quote(self):
  self.assertEqual(list(c.scan(root('第一条第二項第一号の規定「同項第二号」。'))),[])
if __name__=='__main__':unittest.main()
