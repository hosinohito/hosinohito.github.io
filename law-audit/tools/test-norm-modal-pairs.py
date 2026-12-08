import importlib.util,unittest
s=importlib.util.spec_from_file_location('n','norm-modal-pairs.py');n=importlib.util.module_from_spec(s);s.loader.exec_module(n)
def rule(t,scope=1,actor='甲'):
 return {'type':t,'law':'A','scopeIndex':scope,'actor':actor,'action':'行う','hasProviso':False,'deictic':False,'otherModal':False,'path':[t],'conditions':[],'quote':t}
class Test(unittest.TestCase):
 def test_compatible(self):self.assertEqual(n.scan([rule('duty'),rule('permission')])[0]['category'],'compatible-modal-types')
 def test_exempt(self):self.assertEqual(n.scan([rule('duty'),rule('exemption')])[0]['category'],'scope-review')
 def test_scope(self):self.assertEqual(n.scan([rule('duty',1),rule('prohibition',2)]),[])
 def test_actor(self):self.assertEqual(n.scan([rule('duty'),rule('prohibition',actor='乙')]),[])
if __name__=='__main__':unittest.main()
