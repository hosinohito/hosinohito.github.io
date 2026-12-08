import importlib.util,unittest
from pathlib import Path
from lxml import etree as E
s=importlib.util.spec_from_file_location('e',Path(__file__).with_name('effective-date-clauses.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_default(self):self.assertEqual(m.date_kind('公布の日'),'promulgation')
 def test_kind(self):self.assertEqual(m.date_kind('令和八年十二月一日'),'absolute')
 def test_unknown(self):self.assertEqual(m.date_kind('略'),'unknown')
 def test_columns(self):
  a=E.fromstring('<Article><Paragraph Num="1"><ParagraphSentence><Sentence>この法律は、公布の日から施行する。</Sentence></ParagraphSentence><Item Num="1"><ItemSentence><Column><Sentence>第二条の規定</Sentence></Column><Column><Sentence>令和八年十二月一日</Sentence></Column></ItemSentence></Item><Item Num="2"><ItemSentence><Sentence>略</Sentence></ItemSentence></Item></Paragraph></Article>')
  self.assertEqual([r['kind'] for r in m.effective(a)],['promulgation','absolute','unknown'])
 def test_coordination(self):
  a=E.fromstring('<Article><Sentence>Ａ法の施行の日がＢ法の施行の日前である場合（前項に規定する場合を除く。）には、附則第五条第四号中「旧題名」とあるのは、「新題名」とする。</Sentence></Article>')
  r=next(m.coordination(a));self.assertEqual(r['replacement']['selector'],'附則第五条第四号');self.assertEqual(r['conditionExclusion'],'前項に規定する場合を除く。');self.assertEqual(r['laterEventText'],'Ｂ法の施行の日')
 def test_no_order(self):
  a=E.fromstring('<Article><Sentence>同日にこの法律を施行する。</Sentence></Article>');self.assertEqual(list(m.coordination(a)),[])
if __name__=='__main__':unittest.main()
