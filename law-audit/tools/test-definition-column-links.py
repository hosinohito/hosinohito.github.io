import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('definition-column-links.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def node(a,b):return E.fromstring(f'<ItemSentence><Column Num="1"><Sentence>{a}</Sentence></Column><Column Num="2"><Sentence>{b}</Sentence></Column></ItemSentence>')
class T(unittest.TestCase):
 def test_definition(self):self.assertEqual(m.parse(node('物','有体物をいう。')),('物','有体物をいう。'))
 def test_other(self):self.assertIsNone(m.parse(node('甲','乙とする。')))
 def test_missing(self):self.assertIsNone(m.parse(E.fromstring('<ItemSentence/>')))
if __name__=='__main__':unittest.main()
