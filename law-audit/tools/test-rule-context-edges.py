import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('rule-context-edges.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_direct(self):
  e=E.fromstring('<Paragraph><ParagraphSentence><Sentence>甲</Sentence></ParagraphSentence><Item><ItemSentence><Sentence>乙</Sentence></ItemSentence></Item></Paragraph>')
  self.assertEqual([x.text for x in m.directly(e)],['甲'])
 def test_ids(self):
  e=E.fromstring('<Paragraph><ParagraphSentence><Sentence>甲</Sentence><Sentence>甲</Sentence></ParagraphSentence></Paragraph>');a,b=m.directly(e);self.assertNotEqual(m.sid('a','b',a),m.sid('a','b',b))
 def test_marker(self):self.assertIsNotNone(m.MARK.search('第一号から第三号までのいずれか'))
if __name__=='__main__':unittest.main()
