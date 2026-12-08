import importlib.util,sys,unittest,itertools
spec=importlib.util.spec_from_file_location("rule_model","rule-model.py")
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
class Test(unittest.TestCase):
    def test_717_all(self):
        for cause,care in itertools.product((False,True),repeat=2):
            expected=() if not cause else ("owner",) if care else ("occupier",)
            r=m.evaluate(m.WORKS,dict(defect_cause=cause,necessary_care=care))["responsible_party_717_1"]
            self.assertEqual(r["possible"],[expected]);self.assertTrue(r["certain"])
    def test_unknown(self):
        r=m.evaluate(m.WORKS,{"defect_cause":True})["responsible_party_717_1"]
        self.assertEqual(r["possible"],[("occupier",),("owner",)]);self.assertFalse(r["certain"])
    def test_no_trigger(self):
        r=m.evaluate(m.WORKS,{"defect_cause":False})["responsible_party_717_1"]
        self.assertEqual(r["possible"],[()]);self.assertTrue(r["certain"])
    def test_conflict(self):
        a=m.Rule("a","example",(),"act","must")
        b=m.Rule("b","example",(),"act","must_not")
        self.assertTrue(m.evaluate([a,b],{})["act"]["conflict_possible"])
    def test_exception(self):
        f=dict(minor=True,legal_act=True,consent=False,merely_benefit=True,permitted_property=False)
        r=m.evaluate(m.MINOR,f)["cancellation_ground_5"]
        self.assertEqual(r["possible"],[("excluded",)])
    def test_incomplete(self):
        f=dict(minor=True,legal_act=True,consent=False,permitted_property=False)
        self.assertEqual(m.evaluate(m.MINOR,f)["cancellation_ground_5"]["possible"],[("excluded",),("present",)])
if __name__=="__main__":unittest.main()
