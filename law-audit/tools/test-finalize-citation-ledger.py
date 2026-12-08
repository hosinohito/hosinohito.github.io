import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('finalize-citation-ledger.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
def e(law,path,status='exists'):return dict(targetLaw=law,target=path,status=status)
def test(ev,h=None):return m.state(dict(evidence=ev),h)
assert test([e('A',['1']),e('A',['1','1'])])=='target-candidate'
assert test([e('A',['1']),e('B',['1'])])=='competing-targets'
assert test([e('A',['2']),e('A',['1'])])=='competing-targets'
assert test([e('A',['1'],'absent')])=='target-absence-candidate'
assert test([e('A',None,'unresolved')])=='target-unresolved'
assert test([e('A',['1'],'absent')],{'status':'near'})=='possible-historical-target'
print('PASS')
