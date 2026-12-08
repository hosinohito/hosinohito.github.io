import importlib.util,unittest
from lxml import etree as E
s=importlib.util.spec_from_file_location('t','table-totals.py');t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
def table(last='30人',name='計'):
 return E.fromstring(f'<Table><TableRow><TableColumn>甲</TableColumn><TableColumn>１０人</TableColumn></TableRow><TableRow><TableColumn>乙</TableColumn><TableColumn>20人</TableColumn></TableRow><TableRow><TableColumn>{name}</TableColumn><TableColumn>{last}</TableColumn></TableRow></Table>')
class Test(unittest.TestCase):
 def test_equal(self):self.assertTrue(list(t.scan(table()))[0]['equal'])
 def test_wrong(self):self.assertFalse(list(t.scan(table('31人')))[0]['equal'])
 def test_unit(self):self.assertEqual(list(t.scan(table('30円'))),[])
 def test_label(self):self.assertEqual(list(t.scan(table(name='小計'))),[])
if __name__=='__main__':unittest.main()
