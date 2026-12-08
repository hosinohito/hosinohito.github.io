import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('r',Path(__file__).with_name('redundant-alias.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
class T(unittest.TestCase):
 def test_positive(self):self.assertEqual(next(m.occurrences('当該委託を受けた者（以下この節において「受託者」という。）受託者との契約'))['term'],'受託者')
 def test_negative(self):self.assertEqual(list(m.occurrences('当該委託を受けた者（以下この節において「受託者」という。）との契約')),[])
 def test_quote(self):self.assertTrue(next(m.occurrences('「委託を受けた者（以下「受託者」という。）受託者との契約」と改める。'))['quoted'])
 def test_nonidentical(self):self.assertEqual(list(m.occurrences('当該事業（以下「事業」という。）申請書を提出すること。')),[])
if __name__=='__main__':unittest.main()
