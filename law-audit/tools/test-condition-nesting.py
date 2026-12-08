import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('nest',Path(__file__).with_name('condition-nesting.py'));n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
def row(path,mode,keys):
 return {'law':'law','revision':'rev','scope':'MainProvision','scopeIndex':0,'path':path,'status':'quantified-list','mode':mode,'itemKeys':keys,'itemCount':len(keys)}
p=row([('Article','1'),('Paragraph','1')],'all',['1','2'])
c=row([*p['path'],('Item','2')],'any',['1'])
class Tests(unittest.TestCase):
 def test_nested(self):
  count,edges=n.nest([p,c],{n.key(p),n.key(c)});self.assertEqual(count['all_any'],1);self.assertEqual(len(edges),1)
 def test_ambiguous(self):
  count,edges=n.nest([p,p,c],{n.key(p),n.key(c)});self.assertEqual(count['ambiguousScopes'],1);self.assertEqual(edges,[])
 def test_inventory(self):
  count,edges=n.nest([p,c],{n.key(p)});self.assertEqual(count['inventoryMismatch'],1)
 def test_scope(self):
  x=dict(c,scopeIndex=1);count,edges=n.nest([p,x],{n.key(p),n.key(x)});self.assertEqual(edges,[])
if __name__=='__main__':unittest.main()
