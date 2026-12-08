import importlib.util,unittest
spec=importlib.util.spec_from_file_location('bill','bill-lint.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
base=[{'law':'SAMPLE','path':['1'],'text':'目的'},{'law':'SAMPLE','path':['2'],'text':'規定'},{'law':'SAMPLE','path':['2','1'],'text':'数値は十とする。'},{'law':'OTHER','path':['1'],'text':'第二条を準用する。','refs':[{'law':'SAMPLE','path':['2','1']}]}]
class Test(unittest.TestCase):
 def check(self,*ops):return m.lint({'provisions':base,'operations':list(ops)})
 def test_delete(self):
  x=self.check({'op':'delete','law':'SAMPLE','path':['2']});self.assertEqual(x['newStructuralIssues'][0]['kind'],'dangling')
 def test_renumber(self):
  x=self.check({'op':'renumber','law':'SAMPLE','path':['2'],'to':['3']});self.assertEqual(x['newStructuralIssues'][0]['kind'],'dangling')
 def test_replace_wrong_text(self):
  x=self.check({'op':'replace','law':'SAMPLE','path':['2','1'],'old':'二十','new':'三十'});self.assertEqual(x['operationIssues'][0]['kind'],'replace-text-not-unique')
 def test_add_dup(self):
  x=self.check({'op':'add','law':'SAMPLE','path':['2'],'value':{'text':'別規定'}});self.assertEqual(x['operationIssues'][0]['kind'],'add-target-already-exists')
 def test_orphan(self):
  x=self.check({'op':'add','law':'SAMPLE','path':['4','1'],'value':{'text':'別規定'}});self.assertEqual(x['newStructuralIssues'][0]['kind'],'orphan')
 def test_retargeted(self):
  x=self.check({'op':'renumber','law':'SAMPLE','path':['2'],'to':['3']},{'op':'add','law':'SAMPLE','path':['2'],'value':{'text':'別規定'}},{'op':'add','law':'SAMPLE','path':['2','1'],'value':{'text':'別規定'}});self.assertEqual(x['newStructuralIssues'][0]['kind'],'retargeted')
 def test_pass(self):
  x=self.check({'op':'renumber','law':'SAMPLE','path':['2'],'to':['3']},{'op':'replace','law':'OTHER','path':['1'],'old':'第二条','new':'第三条','refs':[{'law':'SAMPLE','path':['3','1']}]});self.assertEqual(x['operationIssues'],[]);self.assertEqual(x['newStructuralIssues'],[])
if __name__=='__main__':unittest.main()
