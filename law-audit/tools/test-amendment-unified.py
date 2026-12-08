import importlib.util,unittest,json
from pathlib import Path
spec=importlib.util.spec_from_file_location('u','amendment-unified.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
S=('MainProvision','',1)
class Test(unittest.TestCase):
 def test_mixed(self):
  ops,_=u.parse('第十条第一項第一号中「旧」を「新」に改め、同項第二号を削り、第三号から第五号までを一号ずつ繰り上げる。')
  p=(('Article','10'),('Paragraph','1'))
  old={(S,p+(('Item',str(i)),)):[('旧' if i==1 else str(i))] for i in range(1,6)}
  a=u.apply(old,ops)
  self.assertEqual([a[(S,p+(('Item',str(i)),))][0] for i in range(1,5)],['新','3','4','5'])
  self.assertEqual(len(old),5)
 def test_add_delete_text(self):
  ops,_=u.parse('第一条第一項中「甲」の下に「乙」を加え、同項中「丙」を削る。')
  p=(('Article','1'),('Paragraph','1'))
  self.assertEqual(u.apply({(S,p):['甲丙']},ops)[(S,p)],['甲乙'])
 def test_jas(self):
  files=['jas-post2022.json','jas-fixed.json','jas-amendment-commands.json']
  if not all(Path(p).exists() for p in files):self.skipTest('official fixtures not present')
  res=u.compare(*(json.loads(Path(p).read_text()) for p in files));self.assertEqual(res['unmatchedTouchedPaths'],0);self.assertEqual(len(res['operations']),9)
 def test_election(self):
  files=['election-pre2021.json','election-fixed.json','election-correction-commands.json']
  if not all(Path(p).exists() for p in files):self.skipTest('official fixtures not present')
  res=u.compare(*(json.loads(Path(p).read_text()) for p in files));self.assertEqual(res['unmatchedMainPaths'],0);self.assertEqual(len(res['operations']),2)
 def test_entire_act(self):
  files=['election-pre2021.json','election-fixed.json','election-correction.txt']
  if not all(Path(p).exists() for p in files):self.skipTest('official fixtures not present')
  a,b=(json.loads(Path(p).read_text()) for p in files[:2])
  res=u.compare_single_document(a,b,Path(files[2]).read_text(),'令和三年六月二日法律第五一号','公職選挙法')
  self.assertEqual(res['unmatchedAllPaths'],0)
 def test_reject(self):
  with self.assertRaises(ValueError):u.parse('第一条第一項中「甲」を削り、未知命令。')
if __name__=='__main__':unittest.main()
