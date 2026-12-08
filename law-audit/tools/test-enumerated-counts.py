import importlib.util,unittest
from lxml import etree as E
s=importlib.util.spec_from_file_location('e','enumerated-counts.py');e=importlib.util.module_from_spec(s);s.loader.exec_module(e)
def root(q,n):
 return E.fromstring('<Law><LawBody><MainProvision><Article Num="1"><Paragraph Num="1"><ParagraphSentence><Sentence>'+q+'</Sentence></ParagraphSentence>'+''.join(f'<Item Num="{i}"><ItemSentence><Sentence>項目</Sentence></ItemSentence></Item>' for i in range(1,n+1))+'</Paragraph></Article></MainProvision></LawBody></Law>')
class Test(unittest.TestCase):
 def test_match(self):
  r=list(e.scan(root('次の二号に掲げる事項。',2)))[0];self.assertEqual(r['expected'],r['actual'])
 def test_wrong(self):
  r=list(e.scan(root('次の二号に掲げる事項。',3)))[0];self.assertNotEqual(r['expected'],r['actual'])
 def test_quote(self):self.assertEqual(list(e.scan(root('「次の二号に掲げる」を改める。',3))),[])
 def test_no_count(self):self.assertEqual(list(e.scan(root('次の各号に掲げる事項。',3))),[])
if __name__=='__main__':unittest.main()
