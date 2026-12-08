import importlib.util,unittest
s=importlib.util.spec_from_file_location('q','quantity-equivalence.py');q=importlib.util.module_from_spec(s);s.loader.exec_module(q)
class Test(unittest.TestCase):
 def test_metric(self):self.assertTrue(list(q.scan('一メートル（百センチメートル）'))[0]['equal'])
 def test_bad(self):self.assertFalse(list(q.scan('一メートル（九十センチメートル）'))[0]['equal'])
 def test_decimal(self):self.assertTrue(list(q.scan('二・五四センチメートル（一インチ）'))[0]['equal'])
 def test_dimension(self):self.assertEqual(list(q.scan('一メートル（一グラム）')),[])
if __name__=='__main__':unittest.main()
