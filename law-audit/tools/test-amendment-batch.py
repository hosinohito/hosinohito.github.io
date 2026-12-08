import importlib.util,unittest,copy,json,zipfile
from pathlib import Path
s=importlib.util.spec_from_file_location('a',Path(__file__).with_name('amendment-batch.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
K=(('MainProvision','',1),(('Article','1'),('Paragraph','1')))
def cmd(lid,date='day',old='甲',new='乙'):return {'lawId':lid,'date':date,'command':f'第一条第一項中「{old}」を「{new}」に改める。','allOccurrences':True}
class T(unittest.TestCase):
 def test_multiple(self):
  state={'a':{K:['甲甲']},'b':{K:['甲甲']}}
  a,report=m.batch(state,[cmd('a'),cmd('b')],'day');self.assertEqual(a['a'][K],['乙乙']);self.assertEqual(a['b'][K],['乙乙']);self.assertEqual(sum(x['matches'] for x in report),4)
 def test_atomic(self):
  state={'a':{K:['甲甲']},'b':{K:['甲甲']}};before=copy.deepcopy(state)
  with self.assertRaises(ValueError):m.batch(state,[cmd('a'),cmd('b',old='不存在')],'day')
  self.assertEqual(state,before)
 def test_future(self):
  state={'a':{K:['甲甲']}};out,r=m.batch(state,[cmd('a','later')],'day');self.assertEqual(out,state);self.assertEqual(r,[])
 def test_ambiguous(self):
  state={'a':{K:['甲','甲']}}
  with self.assertRaises(ValueError):m.batch(state,[cmd('a')],'day')
 def test_leaf(self):
  state={'a':{K:['甲']}};c={'lawId':'a','date':'day','rewriteLeaf':{'path':K[1],'text':'乙'}}
  out,_=m.batch(state,[c],'day');self.assertEqual(out['a'][K],['乙']);self.assertEqual(state['a'][K],['甲'])
  state['a'][(K[0],K[1]+(('Item','1'),))]=['子']
  with self.assertRaises(ValueError):m.batch(state,[c],'day')
 def test_expanded(self):
  q=m.compare(zipfile.ZipFile('laws.zip'),json.load(open('finance-stage-expanded.json')))
  self.assertEqual(q['unmatchedMainPaths'],0);self.assertEqual(len(q['results']),9);self.assertEqual(sum(x['mainPaths'] for x in q['results']),13747)
 def test_actual(self):
  q=m.compare(zipfile.ZipFile('laws.zip'),json.load(open('finance-stage-manifest.json')))
  self.assertEqual(q['unmatchedMainPaths'],0);self.assertEqual(sum(x['matches'] for x in q['results']),6);self.assertEqual(sum(x['mainPaths'] for x in q['results']),2785)
if __name__=='__main__':unittest.main()
