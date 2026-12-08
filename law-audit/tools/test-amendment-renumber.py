import importlib.util,unittest
spec=importlib.util.spec_from_file_location('r','amendment-renumber.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
S=('MainProvision','',1)
def state(start=6,end=12):
 return {(S,(('Article',str(n)),('Paragraph','1'))):[str(n)] for n in range(start,end+1)} | {(S,(('Article',str(n)),)):[''] for n in range(start,end+1)}
class Test(unittest.TestCase):
 def test_official_syntax(self):
  # 2016 Act 102, p.4: original command; synthetic inventory only.
  ops=r.parse('第六条を削り、第七条を第六条とし、第八条から第十二条までを一条ずつ繰り上げる。')
  a=r.apply(state(),ops)
  self.assertEqual([a[(S,(('Article',str(i)),('Paragraph','1')))][0] for i in range(6,12)],list(map(str,range(7,13))))
  self.assertNotIn((S,(('Article','12'),)),a)
 def test_collision(self):
  with self.assertRaises(ValueError):r.apply(state(),r.parse('第七条を第六条とする。'))
 def test_branch(self):
  a=state();a[(S,(('Article','8_2'),))]=['']
  with self.assertRaises(ValueError):r.apply(a,r.parse('第八条から第十二条までを一条ずつ繰り下げる。'))
 def test_invalid(self):
  with self.assertRaises(ValueError):r.parse('第八条から第七条までを一条ずつ繰り上げる。')
 def test_nested(self):
  ops=r.parse('第十条第一項第二号を削り、第三号から第五号までを一号ずつ繰り上げる。')
  parent=(('Article','10'),('Paragraph','1'))
  st={(S,parent+(('Item',str(i)),)):[str(i)] for i in range(1,6)}
  a=r.apply(st,ops);self.assertEqual(a[(S,parent+(('Item','2'),))],['3'])
 def test_missing(self):
  a=state();del a[(S,(('Article','9'),))]
  with self.assertRaises(ValueError):r.apply(a,r.parse('第八条から第十二条までを一条ずつ繰り下げる。'))
if __name__=='__main__':unittest.main()
