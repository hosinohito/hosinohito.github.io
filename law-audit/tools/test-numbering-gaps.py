import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('numbering-gaps.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
assert m.gaps(['1','2','2_2','3'])==([],[])
assert m.gaps(['1','3','5'])==([(2,2),(4,4)],[])
assert m.gaps(['1','2_2','3'])==([(2,2)],['2'])
assert m.gaps(['1','イ']) is None
print('PASS')
