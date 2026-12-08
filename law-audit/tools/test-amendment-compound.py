import importlib.util,json,unittest
from pathlib import Path
r=Path(__file__).parent;s=importlib.util.spec_from_file_location('c',r/'amendment-compound.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
class Tests(unittest.TestCase):
 def test_relative(self):
  ops,_=c.parse('第十条第一項第二号を同項第三号とし、同項第一号を同項第二号とする。')
  self.assertEqual(ops[0],('move',(('Article','10'),('Paragraph','1'),('Item','2')),(('Article','10'),('Paragraph','1'),('Item','3'))))
  self.assertEqual(ops[1][-1][-1],('Item','2'))
 def test_no_antecedent(self):
  with self.assertRaises(ValueError):c.parse('同項第一号を同項第二号とする。')
 def test_collision(self):
  ops,_=c.parse('第十条第一項第一号を同項第二号とする。')
  scope=('MainProvision','',1);p=ops[0][1];q=ops[0][2]
  with self.assertRaises(ValueError):c.apply({(scope,p):['a'],(scope,q):['b']},ops)
 def test_actual(self):
  if not (r/'jas-post2022.json').exists():self.skipTest('official fixtures unavailable')
  ops=[];prev=()
  for t in json.loads((r/'jas-amendment-commands.json').read_text()):
   x,prev=c.parse(t,prev);ops+=x
  a=c.b.rev.inventory(json.loads((r/'jas-post2022.json').read_text()));b=c.b.rev.inventory(json.loads((r/'jas-fixed.json').read_text()))
  actual,_=c.apply(a,ops);f=lambda x:{k:v for k,v in x.items() if k[0][0]=='MainProvision' and k[1][0]==('Article','69')}
  self.assertEqual(f(actual),f(b));self.assertEqual(len(ops),9)
if __name__=='__main__':unittest.main()
