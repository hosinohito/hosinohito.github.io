import importlib.util
from pathlib import Path
s=importlib.util.spec_from_file_location('m',Path(__file__).with_name('citation-role-review.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
assert m.role('の規定を準用する')==('incorporation','の規定を準用')
assert m.role('の規定にかかわらず')==('exception','の規定にかかわらず')
assert m.role('の規定は、別途準用する')==('rule-reference','の規定')
r=[dict(columnTerm='運送人',sourceId='a'),dict(columnTerm='運送人等',sourceId='b')]
assert m.select('運送人をいう',r)==[('運送人','a')]
assert m.select('運送人等をいう',r)==[('運送人等','b')]
assert not m.select('運送人代理人',r)
print('PASS')
