import importlib.util,unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('p',Path(__file__).with_name('penalty-links.py'));p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
class T(unittest.TestCase):
 def test_direct(self):self.assertEqual(p.parse('第十条の二第三項第四号の二の規定に違反した者は、罰金に処する。')[0],(('Article','10_2'),('Paragraph','3'),('Item','4_2')))
 def test_crosslaw(self):self.assertIsNone(p.parse('他法第十条の規定に違反した者'))
 def test_context(self):self.assertIsNone(p.parse('前条の規定に違反した者'))
 def test_missing_parent(self):self.assertIsNone(p.parse('第十条第二号の規定に違反した者'))
if __name__=='__main__':unittest.main()
